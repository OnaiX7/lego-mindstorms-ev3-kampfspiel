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


def start_player(body):
    """Startet den Mitspieler in einem Thread. Liefert den Thread."""
    from body_server import BodyServer

    link = mqtt_link.ClientLink()
    link.connect()  # vor dem Start abonnieren, damit keine Nachricht verloren geht
    thread = threading.Thread(target=BodyServer(body).serve, args=(link,), daemon=True)
    thread.start()
    return thread


def send_raw(*messages):
    """Schickt Rohnachrichten an den Mitspieler, so als käme sie vom Spielleiter."""
    channel = mqtt_link.MqttChannel("tester", mqtt_link.COMMAND_TOPIC, mqtt_link.REPLY_TOPIC)
    channel.connect()
    for message in messages:
        channel.send(message)


class RecordingBody:
    def __init__(self):
        self.calls = []

    def show_status(self, name, hp, max_hp, action_text):
        self.calls.append(("status", name, hp, max_hp, action_text))

    def choose_move(self, names):
        self.calls.append(("choose_move", list(names)))
        return 2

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
        thread = start_player(body)
        remote = RemoteBody(self.host)

        remote.ping()
        remote.show_status("Rex", 80, 100, "Treffer! -20")
        remote.perform("ram")
        self.assertEqual(remote.choose_move(["A", "B", "C"]), 2)
        remote.show_result(True)
        self.host.send_end()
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
            self.host.call("ping", [], timeout_ms=50)

    def test_duplicate_delivery_is_executed_once(self):
        from protocol import encode_request

        body = RecordingBody()
        thread = start_player(body)
        message = encode_request(77, 1, "perform", ["ram"])
        send_raw(message, message, encode_request(77, 2, "end", []))  # QoS 1 darf doppelt zustellen
        thread.join(timeout=2)
        self.assertEqual(body.calls, [("perform", "ram")])

    def test_new_session_resets_sequence_numbers(self):
        from protocol import encode_request

        body = RecordingBody()
        thread = start_player(body)
        send_raw(
            encode_request(1, 50, "perform", ["ram"]),
            encode_request(2, 1, "perform", ["whirl"]),  # Spielleiter wurde neu gestartet
            encode_request(2, 2, "end", []),
        )
        thread.join(timeout=2)
        self.assertEqual(body.calls, [("perform", "ram"), ("perform", "whirl")])

    def test_garbage_messages_are_ignored(self):
        from protocol import encode_request

        body = RecordingBody()
        thread = start_player(body)
        send_raw("kaputt", "{}", encode_request(1, 1, "perform", ["ram"]), encode_request(1, 2, "end", []))
        thread.join(timeout=2)
        self.assertEqual(body.calls, [("perform", "ram")])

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

        for seed in range(5):
            fake_mqtt.install()
            self.host = mqtt_link.HostLink()
            self.host.connect()
            random.seed(seed)
            fighters = create_fighters()
            host_body, player_body = Result(), Result()
            thread = start_player(player_body)
            battle = Battle(fighters)

            Game(battle, [host_body, RemoteBody(self.host)]).play()
            self.host.send_end()
            thread.join(timeout=2)

            winner = battle.winner()
            self.assertIsNotNone(winner)
            self.assertEqual(host_body.outcome, fighters[0] is winner)
            self.assertEqual(player_body.outcome, fighters[1] is winner)


if __name__ == "__main__":
    unittest.main()
