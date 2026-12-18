"""Kampf über die Webseite: Verbindung zu den Robotern (paho gegen echten EV3-Code) und Spielverwaltung."""

import contextlib
import importlib
import io
import threading
import time
import types
import unittest

from config import MQTT_TOPIC
from protocol import LinkError, PlayerTimeout, decode_request, encode_reply
from tests import fake_mqtt
from web.match import MatchManager, SetupError, parse_setup
from web.pc_mqtt_link import PcHostLink

mqtt_link = None  # erst nach dem Installieren der Fake-Module importierbar


def setUpModule():
    global mqtt_link
    fake_mqtt.install()
    mqtt_link = importlib.import_module("mqtt_link")


def tearDownModule():
    fake_mqtt.uninstall()


class FakePahoClient:
    """Verhält sich wie paho-mqtt und hängt am Fake-Broker der EV3-Tests."""

    def __init__(self, client_id, responder=None, connect_error=None, refuse=False):
        self.client_id = client_id
        self.on_connect = None
        self.on_message = None
        self.published = []
        self.subscriptions = []
        self.responder = responder        # Funktion(topic, text) -> Antworttext oder None
        self._connect_error = connect_error
        self._refuse = refuse

    def username_pw_set(self, username, password):
        self.credentials = (username, password)

    def connect(self, host, port, keepalive):
        if self._connect_error:
            raise self._connect_error

    def loop_start(self):
        self.on_connect(self, None, {}, _Reason(self._refuse))

    def loop_stop(self):
        pass

    def disconnect(self):
        pass

    def subscribe(self, topic, qos=0):
        self.subscriptions.append(topic)
        inbox = _Inbox(self)
        subscriber = types.SimpleNamespace(_queue=inbox)
        with fake_mqtt._BROKER_LOCK:
            fake_mqtt._SUBSCRIBERS.setdefault(topic, []).append(subscriber)

    def publish(self, topic, payload, qos=0):
        self.published.append((topic, payload))
        if self.responder is not None:
            reply = self.responder(topic, payload)
            if reply is not None:
                self._deliver(reply)
        with fake_mqtt._BROKER_LOCK:
            for subscriber in fake_mqtt._SUBSCRIBERS.get(topic, []):
                subscriber._queue.append((topic.encode(), payload.encode()))
        return types.SimpleNamespace(rc=0)

    def _deliver(self, text):
        self.on_message(self, None, types.SimpleNamespace(payload=text.encode()))


class _Reason:
    def __init__(self, failed):
        self.is_failure = failed

    def __str__(self):
        return "Not authorized"


class _Inbox(list):
    """Nachrichten des EV3-Codes an die Webseite landen direkt im on_message-Callback."""

    def __init__(self, client):
        super().__init__()
        self._client = client

    def append(self, item):
        topic, payload = item
        self._client._deliver(payload.decode())


def make_link(slot, **client_options):
    clients = []

    def factory(client_id):
        client = FakePahoClient(client_id, **client_options)
        clients.append(client)
        return client

    link = PcHostLink(slot, host="broker", port=1883, username="u", password="p", client_factory=factory)
    return link, clients


class PcHostLinkTest(unittest.TestCase):
    def setUp(self):
        fake_mqtt.install()

    def test_call_returns_the_value_of_the_matching_reply(self):
        def responder(topic, text):
            request = decode_request(text)
            return encode_reply(request.session, request.seq, "pong")

        link, clients = make_link(1, responder=responder)
        link.connect()
        self.assertEqual(link.call("ping", [], 1000), "pong")
        self.assertEqual(clients[0].subscriptions, [MQTT_TOPIC])
        self.assertEqual(clients[0].published[0][0], MQTT_TOPIC)
        self.assertEqual(decode_request(clients[0].published[0][1]).robot, 1)
        self.assertEqual(clients[0].credentials, ("u", "p"))

    def test_each_slot_has_its_own_client_id_and_addresses_its_robot(self):
        upper, upper_clients = make_link(0)
        lower, lower_clients = make_link(1)
        upper.connect()
        lower.connect()
        self.assertEqual(upper_clients[0].subscriptions, [MQTT_TOPIC])
        self.assertEqual(lower_clients[0].subscriptions, [MQTT_TOPIC])
        self.assertNotEqual(upper_clients[0].client_id, lower_clients[0].client_id)

    def test_foreign_and_stale_replies_are_ignored(self):
        holder = {}

        def responder(topic, text):
            request = decode_request(text)
            client = holder["client"]
            client._deliver(encode_reply(request.session + 1, request.seq, "falsche Sitzung"))
            client._deliver(encode_reply(request.session, request.seq + 5, "falsche Nummer"))
            client._deliver("kein json")
            return encode_reply(request.session, request.seq, "richtig")

        link, clients = make_link(0, responder=responder)
        link.connect()
        holder["client"] = clients[0]
        self.assertEqual(link.call("status", [], 1000), "richtig")

    def test_timeout_names_the_robot(self):
        link, _ = make_link(1)
        link.connect()
        with self.assertRaises(PlayerTimeout) as caught:
            link.call("ping", [], 30)
        self.assertIn("Roboter unten", str(caught.exception))

    def test_unreachable_broker_is_a_link_error(self):
        link, _ = make_link(0, connect_error=OSError("Connection refused"))
        with self.assertRaises(LinkError) as caught:
            link.connect()
        self.assertIn("broker:1883", str(caught.exception))

    def test_refused_login_is_a_link_error(self):
        link, _ = make_link(0, refuse=True)
        with self.assertRaises(LinkError) as caught:
            link.connect()
        self.assertIn("Anmeldung", str(caught.exception))

    def test_send_end_after_disconnect_does_not_raise(self):
        link, _ = make_link(0)
        link.connect()
        link.disconnect()
        link.send_end()


class RecordingBody:
    """Der Roboter-EV3: merkt sich, was ihm die Webseite befiehlt."""

    def __init__(self):
        self.calls = []

    def show_status(self, view):
        self.calls.append("status")

    def walk(self, legs):
        self.calls.append("walk")

    def turn(self, degrees):
        self.calls.append("turn")

    def perform(self, move_id):
        self.calls.append("perform:" + move_id)

    def show_result(self, has_won):
        self.calls.append("result:{}".format(has_won))


def start_robot(slot, body):
    """Startet den echten EV3-Code (ClientLink + BodyServer) in einem Thread."""
    from body_server import BodyServer

    link = mqtt_link.ClientLink(slot)
    link.connect()
    thread = threading.Thread(target=BodyServer(body).serve, args=(link,), daemon=True)
    thread.start()
    return thread


def wait_until(condition, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


def computer_setup(mode):
    return {"mode": mode, "players": [
        {"character": "pikachu", "control": "computer"},
        {"character": "glurak", "control": "computer"},
    ]}


class LiveMatchTest(unittest.TestCase):
    """Ganzes Spiel: Webseite (paho) -> Broker -> echter EV3-Code."""

    def setUp(self):
        fake_mqtt.install()

    def test_full_game_drives_both_robots(self):
        bodies = [RecordingBody(), RecordingBody()]
        threads = [start_robot(slot, bodies[slot]) for slot in range(2)]
        manager = MatchManager(lambda slot: make_link(slot)[0], speed=0)
        manager.start(computer_setup("live"))
        match = manager.match
        self.assertTrue(wait_until(lambda: not match.running), "Spiel endet nicht")

        snapshot = match.hub.snapshot()
        self.assertEqual(snapshot["phase"], "finished")
        for body in bodies:
            self.assertIn("status", body.calls)
            self.assertIn("walk", body.calls)
            self.assertTrue(any(call.startswith("perform:") for call in body.calls))
            self.assertEqual(sum(call.startswith("result:") for call in body.calls), 1)
        self.assertEqual(sorted(body.calls[-1] for body in bodies), ["result:False", "result:True"])
        for thread in threads:  # END-Befehl beendet beide Roboter-Programme
            thread.join(3)
            self.assertFalse(thread.is_alive())

    def test_missing_robot_stops_before_the_fight_with_a_hint(self):
        start_robot(0, RecordingBody())  # nur der obere Roboter läuft
        links = []

        def factory(slot):
            link, _ = make_link(slot)
            link._wait_for_reply = _fast_timeout(link)
            links.append(link)
            return link

        manager = MatchManager(factory, speed=0)
        with self.assertRaises(LinkError) as caught:
            manager.start(computer_setup("live"))
        self.assertIn("Roboter unten", str(caught.exception))
        self.assertIn("Mitspieler unten", str(caught.exception))
        self.assertNotIn("Roboter oben antwortet", str(caught.exception))
        self.assertIsNone(manager.match)

    def test_robot_check_reports_each_robot(self):
        start_robot(1, RecordingBody())
        manager = MatchManager(lambda slot: _quick(make_link(slot)[0]), speed=0)
        upper, lower = manager.check_robots()
        self.assertFalse(upper["online"])
        self.assertIn("Keine Antwort", upper["error"])
        self.assertIn("Web: Roboter oben", upper["error"])
        self.assertEqual((lower["online"], lower["name"]), (True, "unten"))


def _fast_timeout(link):
    original = link._wait_for_reply
    return lambda seq, timeout_ms: original(seq, 150)


def _quick(link):
    link._wait_for_reply = _fast_timeout(link)
    return link


class MatchManagerTest(unittest.TestCase):
    def test_setup_validation(self):
        good = computer_setup("virtual")
        self.assertEqual(parse_setup(good)["players"][0], {"character": "pikachu", "control": "computer"})
        bad_setups = [
            None, "x", {}, {"players": []},
            {"mode": "teleport", "players": good["players"]},
            {"mode": "virtual", "players": [{"character": "pikachu"}, {"character": "rex"}]},
            {"mode": "virtual", "players": [{"character": "pikachu"}, {"character": "glurak", "control": "bot"}]},
        ]
        for bad in bad_setups:
            with self.assertRaises(SetupError, msg=repr(bad)):
                parse_setup(bad)

    def test_computer_against_computer_finishes_on_screen(self):
        manager = MatchManager(None, speed=0)
        manager.start(computer_setup("virtual"))
        self.assertTrue(wait_until(lambda: not manager.match.running))
        snapshot = manager.match.hub.snapshot()
        self.assertEqual(snapshot["phase"], "finished")
        self.assertIn(snapshot["winner"], (0, 1))
        self.assertEqual(snapshot["players"][1 - snapshot["winner"]]["hp"], 0)
        kinds = {event["type"] for event in snapshot["events"]}
        self.assertTrue({"turn", "attack", "hit", "win"} <= kinds)

    def test_starting_a_new_match_stops_the_old_one(self):
        manager = MatchManager(None, speed=0)
        human = {"mode": "virtual", "players": [
            {"character": "pikachu", "control": "human"},
            {"character": "glurak", "control": "human"},
        ]}
        manager.start(human)
        first = manager.match
        self.assertTrue(wait_until(lambda: first.hub.snapshot()["prompt"] is not None))
        manager.start(human)
        self.assertFalse(first.running)
        self.assertEqual(manager.match_id, 2)
        manager.stop()
        self.assertFalse(manager.match.running)

    def test_unexpected_error_is_shown_not_swallowed(self):
        manager = MatchManager(None, speed=0)
        manager.start(computer_setup("virtual"))
        manager.stop()
        match = manager.match

        class Broken:
            def play(self):
                raise RuntimeError("kaputt")

        from web.match import Match
        broken = Match(match.hub, Broken(), [])
        with contextlib.redirect_stderr(io.StringIO()):  # der Fehler wird absichtlich ausgegeben
            broken.start()
            broken._thread.join(3)
        self.assertEqual(match.hub.snapshot()["phase"], "error")
        self.assertIn("kaputt", match.hub.snapshot()["error"])


if __name__ == "__main__":
    unittest.main()


class RobotNamesTest(unittest.TestCase):
    def test_default_names_are_the_positions(self):
        from web.pc_mqtt_link import robot_label
        self.assertEqual((robot_label(0), robot_label(1)), ("oben", "unten"))

    def test_custom_names_are_shown_with_their_position(self):
        from unittest import mock
        import config
        from web.pc_mqtt_link import robot_label
        with mock.patch.object(config, "ROBOT_NAMES", ("Alpha", "Beta")):
            self.assertEqual((robot_label(0), robot_label(1)), ("Alpha (oben)", "Beta (unten)"))
            link, _ = make_link(1)
            self.assertEqual(link.robot_name, "Roboter Beta (unten)")
            manager = MatchManager(lambda slot: _quick(make_link(slot)[0]), speed=0)
            self.assertEqual([r["name"] for r in manager.check_robots()], ["Alpha (oben)", "Beta (unten)"])
