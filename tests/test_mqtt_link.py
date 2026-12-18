import importlib
import random
import threading
import unittest

from tests import fake_mqtt

mqtt_link = None  # wird erst importiert, wenn die Fake-Module installiert sind


def setUpModule():
    global mqtt_link
    fake_mqtt.install()
    mqtt_link = importlib.import_module("mqtt_link")


def tearDownModule():
    fake_mqtt.uninstall()


def start_player(slot, body):
    """Startet einen Mitspieler in einem Thread. Liefert (thread, link)."""
    from body_server import BodyServer

    link = mqtt_link.ClientLink(slot)
    link.connect()  # vor dem Start abonnieren, damit keine Nachricht verloren geht
    thread = threading.Thread(target=BodyServer(body).serve, args=(link,), daemon=True)
    thread.start()
    return thread, link


class RecordingBody:
    def __init__(self):
        self.calls = []

    def show_status(self, name, hp, max_hp, action_text):
        self.calls.append(("status", name, hp, max_hp, action_text))

    def choose_move(self, names):
        self.calls.append(("choose_move", list(names)))
        return 2

    def choose_target(self, names):
        return 1

    def perform(self, move_id):
        self.calls.append(("perform", move_id))

    def show_result(self, has_won):
        self.calls.append(("result", has_won))


class MqttLinkTest(unittest.TestCase):
    def setUp(self):
        fake_mqtt.install()  # frischer Broker pro Test
        self.host = mqtt_link.HostLink()
        self.host.connect()

    def test_commands_reach_the_player_and_replies_come_back(self):
        from remote_body import RemoteBody

        body = RecordingBody()
        thread, _ = start_player(1, body)
        remote = RemoteBody(self.host, 1)

        remote.ping()
        remote.show_status("Rex", 80, 100, "Treffer! -20")
        remote.perform("ram")
        self.assertEqual(remote.choose_move(["A", "B", "C"]), 2)
        self.assertEqual(remote.choose_target(["X", "Y"]), 1)
        remote.show_result(True)
        self.host.broadcast_end()
        thread.join(timeout=2)

        self.assertFalse(thread.is_alive())
        self.assertEqual(body.calls, [
            ("status", "Rex", 80, 100, "Treffer! -20"),
            ("perform", "ram"),
            ("choose_move", ["A", "B", "C"]),
            ("result", True),
        ])

    def test_missing_player_causes_timeout(self):
        from protocol import PlayerTimeout

        with self.assertRaises(PlayerTimeout):
            self.host.call(1, "ping", [], timeout_ms=50)

    def test_player_ignores_commands_for_other_slots(self):
        from protocol import PlayerTimeout

        body = RecordingBody()
        start_player(1, body)
        with self.assertRaises(PlayerTimeout):
            self.host.call(2, "status", ["Rex", 1, 1, ""], timeout_ms=50)
        self.assertEqual(body.calls, [])

    def test_duplicate_delivery_is_executed_once(self):
        from protocol import encode_request

        body = RecordingBody()
        thread, link = start_player(1, body)
        message = encode_request(77, 1, 1, "perform", ["ram"])
        client = mqtt_link.MqttChannel("tester", mqtt_link.COMMAND_TOPIC, mqtt_link.REPLY_TOPIC)
        client.connect()
        client.send(message)
        client.send(message)  # QoS 1 darf doppelt zustellen
        client.send(encode_request(77, 2, mqtt_link.ALL, "end", []))
        thread.join(timeout=2)
        self.assertEqual(body.calls, [("perform", "ram")])

    def test_new_session_resets_sequence_numbers(self):
        from protocol import encode_request

        body = RecordingBody()
        thread, _ = start_player(1, body)
        sender = mqtt_link.MqttChannel("tester", mqtt_link.COMMAND_TOPIC, mqtt_link.REPLY_TOPIC)
        sender.connect()
        sender.send(encode_request(1, 50, 1, "perform", ["ram"]))
        sender.send(encode_request(2, 1, 1, "perform", ["whirl"]))  # Spielleiter neu gestartet
        sender.send(encode_request(2, 2, mqtt_link.ALL, "end", []))
        thread.join(timeout=2)
        self.assertEqual(body.calls, [("perform", "ram"), ("perform", "whirl")])

    def test_complete_game_over_mqtt(self):
        from battle import Battle
        from game import Game
        from remote_body import RemoteBody
        from roster import create_fighters
        from tools.console_body import ConsoleBody

        class Result(ConsoleBody):
            def __init__(self):
                ConsoleBody.__init__(self, "x", verbose=False)
                self.outcome = None

            def show_result(self, has_won):
                self.outcome = has_won

        random.seed(3)
        fighters = create_fighters(2)
        remote_bodies = [Result() for _ in range(3)]
        threads = [start_player(slot, remote_bodies[slot - 1])[0] for slot in (1, 2, 3)]
        host_body = Result()
        bodies = [host_body] + [RemoteBody(self.host, slot) for slot in (1, 2, 3)]
        battle = Battle(fighters)

        Game(fighters, bodies, battle).play()
        self.host.broadcast_end()
        for thread in threads:
            thread.join(timeout=2)

        winner = battle.winning_team()
        self.assertIsNotNone(winner)
        for fighter, body in zip(fighters, [host_body] + remote_bodies):
            self.assertEqual(body.outcome, fighter.team == winner)


if __name__ == "__main__":
    unittest.main()
