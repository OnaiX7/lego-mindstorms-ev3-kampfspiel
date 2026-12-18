import unittest

from battle import Battle
from messages import announcement, movement, outcome, turn_banner
from moves import get_move
from roster import create_fighters
from status_view import StatusView, status_from_args
from text_wrap import wrap_text
from tests.helpers import ScriptedRng


class WrapTextTest(unittest.TestCase):
    def test_short_text_stays_on_one_line(self):
        self.assertEqual(wrap_text("Daneben!", 10), ["Daneben!"])

    def test_wraps_at_word_boundary(self):
        self.assertEqual(wrap_text("Treffer! Volt -20", 10), ["Treffer!", "Volt -20"])

    def test_overlong_word_is_cut(self):
        self.assertEqual(wrap_text("abcdefghij", 4), ["abcd"])

    def test_empty_text(self):
        self.assertEqual(wrap_text("", 10), [])

    def test_newline_forces_a_break(self):
        self.assertEqual(wrap_text("Treffer!\nWand -8 Besiegt!", 10), ["Treffer!", "Wand -8", "Besiegt!"])


class RosterTest(unittest.TestCase):
    def test_two_fighters_with_matching_slots(self):
        self.assertEqual([fighter.slot for fighter in create_fighters()], [0, 1])

    def test_every_fighter_can_heal_and_attack(self):
        for fighter in create_fighters():
            self.assertEqual({move.is_heal for move in fighter.moves}, {True, False})

    def test_fighters_start_at_time_zero(self):
        self.assertEqual([fighter.time for fighter in create_fighters()], [0, 0])


class StatusViewTest(unittest.TestCase):
    def test_roundtrip_through_json_style_lists(self):
        view = StatusView("Rex", 80, 100, (1, 2), (3, 4), "Treffer!\nWand -8")
        args = view.to_args()
        self.assertEqual(args[3], [1, 2])  # als Liste, damit JSON sie überträgt
        restored = status_from_args(args)
        self.assertEqual(
            (restored.name, restored.hp, restored.max_hp, restored.position, restored.enemy_position, restored.text),
            ("Rex", 80, 100, (1, 2), (3, 4), "Treffer!\nWand -8"),
        )


class MessagesTest(unittest.TestCase):
    def setUp(self):
        self.rex, self.volt = create_fighters()
        self.battle = Battle([self.rex, self.volt], ScriptedRng(*([0] * 10)))

    def test_turn_banner_and_movement(self):
        self.assertEqual(turn_banner(self.rex, self.rex), "Dein Zug!")
        self.assertEqual(turn_banner(self.rex, self.volt), "Rex ist dran")
        self.assertEqual(movement(self.rex, self.rex), "Du laeufst")
        self.assertEqual(movement(self.rex, self.volt), "Rex laeuft")

    def test_announcement(self):
        ram = get_move("ram")
        self.assertEqual(announcement(self.rex, ram, self.rex), "Rammen!")
        self.assertEqual(announcement(self.rex, ram, self.volt), "Rex nutzt Rammen")

    def test_hit_text(self):
        self.rex.position, self.volt.position = (1, 2), (1, 3)
        result = self.battle.resolve(self.rex, get_move("ram"))
        self.assertEqual(outcome(result), "Treffer! Volt -20")

    def test_wall_and_defeat_texts(self):
        self.rex.position, self.volt.position = (1, 4), (1, 5)
        result = self.battle.resolve(self.rex, get_move("ram"))
        self.assertEqual(outcome(result), "Treffer! Volt -20\nWand -8")
        self.volt.hp = 5
        kill = self.battle.resolve(self.rex, get_move("ram"))
        self.assertEqual(outcome(kill), "Treffer! Volt -5\nBesiegt!")

    def test_heal_text(self):
        self.rex.hp = 50
        result = self.battle.resolve(self.rex, get_move("repair"))
        self.assertEqual(outcome(result), "Rex +25 HP")


if __name__ == "__main__":
    unittest.main()


class LocalSettingsTest(unittest.TestCase):
    """mqtt_secrets.py darf Broker-Adresse, Topic-Basis und Login überschreiben."""

    def tearDown(self):
        import importlib
        import sys
        sys.modules.pop("mqtt_secrets", None)
        importlib.reload(importlib.import_module("config"))

    def reload_config_with(self, **settings):
        import importlib
        import sys
        import types
        module = types.ModuleType("mqtt_secrets")
        module.__dict__.update(settings)
        sys.modules["mqtt_secrets"] = module
        return importlib.reload(importlib.import_module("config"))

    def test_local_file_overrides_defaults(self):
        config = self.reload_config_with(
            MQTT_BROKER_IP="10.0.0.5", MQTT_TOPIC="meinclub", MQTT_USERNAME="u", MQTT_PASSWORD="p")
        self.assertEqual((config.MQTT_BROKER_IP, config.MQTT_USERNAME, config.MQTT_PASSWORD), ("10.0.0.5", "u", "p"))
        self.assertEqual(config.MQTT_TOPIC, "meinclub")
        self.assertEqual(config.MQTT_BROKER_PORT, 1883)  # nicht angegeben: Standard

    def test_old_setting_name_still_works(self):
        config = self.reload_config_with(MQTT_TOPIC_BASE="alt/topic")
        self.assertEqual(config.MQTT_TOPIC, "alt/topic")

    def test_login_only_file_keeps_default_broker(self):
        config = self.reload_config_with(MQTT_USERNAME="u", MQTT_PASSWORD="p")
        self.assertEqual(config.MQTT_BROKER_IP, "192.168.0.10")
        self.assertEqual(config.MQTT_TOPIC, "ev3kampfspiel")


class BodyServerCallbackTest(unittest.TestCase):
    def test_on_request_is_called_for_every_request_including_end(self):
        from body_server import BodyServer
        from protocol import Command, Request

        class ScriptedLink:
            def __init__(self, requests):
                self._requests = list(requests)
                self.replies = []

            def wait_for_request(self):
                return self._requests.pop(0)

            def reply(self, request, value):
                self.replies.append((request.command, value))

        link = ScriptedLink([Request(1, 1, Command.PING, []), Request(1, 2, Command.END, [])])
        seen = []
        BodyServer(object()).serve(link, lambda request: seen.append(request.command))
        self.assertEqual(seen, [Command.PING, Command.END])
        self.assertEqual(len(link.replies), 1)  # END wird nicht beantwortet


class RobotErrorReportingTest(unittest.TestCase):
    """Ein Hardwarefehler auf dem Roboter wird als Fehlermeldung zurückgeschickt, nicht verschwiegen."""

    def test_failing_body_is_reported_to_the_host(self):
        from body_server import BodyServer
        from protocol import Command, LinkError, Request
        from remote_body import RemoteBody

        class BrokenBody:
            def perform(self, move_id):
                raise TypeError("unexpected keyword argument 'then'")

        shown = []
        server = BodyServer(BrokenBody(), lambda command, text: shown.append((command, text)))

        class DirectLink:
            def call(self, command, args, timeout_ms):
                return server.handle(Request(1, 1, command, args))

        with self.assertRaises(LinkError) as caught:
            RemoteBody(DirectLink()).perform("laser")
        self.assertIn("perform", str(caught.exception))
        self.assertIn("TypeError", str(caught.exception))
        self.assertEqual(shown[0][0], Command.PERFORM)
