import importlib
import random
import threading
import unittest

from config import command_topic, reply_topic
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

    link = mqtt_link.ClientLink(1)
    link.connect()  # vor dem Start abonnieren, damit keine Nachricht verloren geht
    thread = threading.Thread(target=BodyServer(body).serve, args=(link,), daemon=True)
    thread.start()
    return thread


def send_raw(*messages):
    """Schickt Rohnachrichten an den Mitspieler, so als käme sie vom Spielleiter."""
    channel = mqtt_link.MqttChannel("tester", command_topic(1), reply_topic(1))
    channel.connect()
    for message in messages:
        channel.send(message)


class RecordingBody:
    def __init__(self):
        self.calls = []

    def show_status(self, view):
        self.calls.append(("status", view.name, view.hp, view.position, view.enemy_position, view.text))

    def choose_destination(self, own, enemy, allowed):
        self.calls.append(("choose_destination", own, enemy, allowed))
        return allowed[-1]

    def choose_move(self, names):
        self.calls.append(("choose_move", list(names)))
        return 2

    def walk(self, legs):
        self.calls.append(("walk", legs))

    def turn(self, degrees):
        self.calls.append(("turn", degrees))

    def perform(self, move_id):
        self.calls.append(("perform", move_id))

    def show_result(self, has_won):
        self.calls.append(("result", has_won))


class MqttLinkTest(unittest.TestCase):
    def setUp(self):
        fake_mqtt.install()  # frischer Broker pro Test
        self.host = mqtt_link.HostLink(1)
        self.host.connect()

    def test_commands_reach_the_player_and_replies_come_back(self):
        from remote_body import RemoteBody
        from status_view import StatusView

        body = RecordingBody()
        thread = start_player(body)
        remote = RemoteBody(self.host)

        remote.ping()
        remote.show_status(StatusView("Rex", 80, 100, (1, 2), (1, 4), "Treffer!\nWand -8"))
        destination = remote.choose_destination((1, 1), (1, 4), [(1, 1), (1, 2), (2, 1)])
        remote.walk([[0, 350], [-90, 400]])
        remote.turn(180)
        remote.perform("ram")
        self.assertEqual(remote.choose_move(["A", "B", "C"]), 2)
        remote.show_result(True)
        self.host.send_end()
        thread.join(timeout=2)

        self.assertFalse(thread.is_alive())
        self.assertEqual(destination, (2, 1))  # Tupel, obwohl JSON Listen überträgt
        self.assertEqual(body.calls, [
            ("status", "Rex", 80, (1, 2), (1, 4), "Treffer!\nWand -8"),
            ("choose_destination", (1, 1), (1, 4), [(1, 1), (1, 2), (2, 1)]),
            ("walk", [[0, 350], [-90, 400]]),
            ("turn", 180),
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
        from computer_player import ComputerBody
        from game import Game
        from remote_body import RemoteBody
        from roster import create_fighters

        class RecordingComputer(ComputerBody):
            """Spielt selbst (Computer) und merkt sich das Ergebnis. Im Spiel säße hier ein Mensch."""

            outcome = None

            def show_result(self, has_won):
                self.outcome = has_won

        def no_pause(milliseconds):
            pass

        for seed in range(5):
            fake_mqtt.install()
            self.host = mqtt_link.HostLink(1)
            self.host.connect()
            random.seed(seed)
            battle = Battle(create_fighters())
            host_body = RecordingComputer(battle.fighters[0], battle, no_pause)
            player_body = RecordingComputer(battle.fighters[1], battle, no_pause)
            thread = start_player(player_body)

            Game(battle, [host_body, RemoteBody(self.host)]).play()
            self.host.send_end()
            thread.join(timeout=2)

            winner = battle.winner()
            self.assertIsNotNone(winner)
            self.assertEqual(host_body.outcome, battle.fighters[0] is winner)
            self.assertEqual(player_body.outcome, battle.fighters[1] is winner)


if __name__ == "__main__":
    unittest.main()
