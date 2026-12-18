"""Tests für den EV3-spezifischen Code, mit simulierter pybricks-Bibliothek (tests/fake_pybricks.py)."""

import importlib
import unittest

from tests import fake_pybricks as fake

ev3_robot = ev3_menu = ev3_screen = None


def setUpModule():
    global ev3_robot, ev3_menu, ev3_screen
    fake.install()
    ev3_robot = importlib.import_module("ev3_robot")
    ev3_menu = importlib.import_module("ev3_menu")
    ev3_screen = importlib.import_module("ev3_screen")


def tearDownModule():
    fake.uninstall()


class DrivingTest(unittest.TestCase):
    def setUp(self):
        fake.reset()
        self.robot = ev3_robot.Ev3Robot(fake.FakeEv3())

    def assert_arrived_at(self, expected_x, tolerance=3):
        self.assertAlmostEqual(fake.state["x"], expected_x, delta=tolerance)

    def test_one_field_ends_in_the_middle_of_the_next_field(self):
        self.robot.walk([[0, 350]])
        self.assert_arrived_at(350)

    def test_several_fields_do_not_accumulate_errors(self):
        self.robot.walk([[0, 350]] * 3)
        self.assert_arrived_at(3 * 350)

    def test_sideways_pitch_of_400_mm(self):
        fake.state["pitch"] = 400
        self.robot.walk([[90, 400], [0, 400]])
        self.assert_arrived_at(800)
        self.assertIn(("turn", 90), fake.state["log"])

    def test_tape_corrects_a_start_that_is_off_center(self):
        for offset in (-25, 0, 25):
            fake.reset()
            fake.state["x"] = float(offset)
            robot = ev3_robot.Ev3Robot(fake.FakeEv3())
            robot.walk([[0, 350]])
            self.assert_arrived_at(350)  # immer die nächste Feldmitte, egal wo er startete

    def test_turn_only_when_needed(self):
        self.robot.walk([[0, 350]])
        self.assertNotIn("turn", [entry[0] for entry in fake.state["log"]])
        self.robot.turn(180)
        self.robot.turn(0)
        self.assertEqual([e for e in fake.state["log"] if e[0] == "turn"], [("turn", 180)])

    def test_lost_tape_stops_instead_of_driving_forever(self):
        fake.state["tape"] = 0
        fake.state["pitch"] = 10 ** 9  # nirgends Band
        self.robot.walk([[0, 350]])
        self.assertLess(fake.state["x"], 400)  # nach höchstens einem Feldabstand angehalten
        self.assertEqual(fake.state["speed"], 0.0)

    def test_without_color_sensor_drives_the_nominal_distance(self):
        fake.reset()
        fake.state["missing"] = {fake.Port.S3}
        robot = ev3_robot.Ev3Robot(fake.FakeEv3())
        robot.walk([[0, 350]])
        self.assertEqual(fake.state["x"], 350)

    def test_without_motors_nothing_moves_but_nothing_crashes(self):
        fake.reset()
        fake.state["missing"] = {fake.Port.B, fake.Port.C}
        robot = ev3_robot.Ev3Robot(fake.FakeEv3())
        robot.walk([[90, 350]])
        robot.turn(90)
        robot.perform("spin", "whirr")  # nur der Sound läuft
        self.assertEqual(fake.state["log"], [])


class PerformanceTest(unittest.TestCase):
    def setUp(self):
        fake.reset()
        self.ev3 = fake.FakeEv3()
        self.robot = ev3_robot.Ev3Robot(self.ev3)

    def test_failing_gesture_does_not_abort_the_game(self):
        from unittest import mock

        with mock.patch.object(fake.Motor, "run_angle", side_effect=OSError("Motor blockiert")):
            self.robot.perform("lunge", "crash")  # darf keine Ausnahme werfen
        self.assertIn(("motor_stop", "B"), fake.state["log"])  # die Motoren werden trotzdem freigegeben

    def test_gesture_and_sound_play_together(self):
        self.robot.perform("lunge", "crash")
        self.assertEqual(self.ev3.speaker.beeps, [(220, 60), (110, 140)])
        runs = [entry for entry in fake.state["log"] if entry[0] == "run_angle"]
        self.assertEqual(len(runs), 4)  # vor und zurück, je zwei Motoren
        self.assertEqual(fake.state["log"][-2:], [("motor_stop", "B"), ("motor_stop", "C")])

    def test_sound_only_move(self):
        self.robot.perform("none", "laser")
        self.assertEqual(len(self.ev3.speaker.beeps), 5)
        self.assertFalse([e for e in fake.state["log"] if e[0] == "run_angle"])

    def test_every_gesture_and_sound_used_by_the_moves_is_defined(self):
        from moves import MOVES
        for move in MOVES.values():
            self.assertIn(move.gesture, ev3_robot.GESTURES)
            self.assertIn(move.sound, ev3_robot.SOUNDS)
        self.assertIn("victory", ev3_robot.SOUNDS)
        self.assertIn("defeat", ev3_robot.SOUNDS)


class ScreenTest(unittest.TestCase):
    def setUp(self):
        self.ev3 = fake.FakeEv3()
        self.screen = ev3_screen.Ev3Screen(self.ev3)

    def view(self, **changes):
        from status_view import StatusView
        values = dict(name="Bruno", hp=100, max_hp=100, position=(3, 5), enemy_position=(0, 0),
                      text="Treffer! Volt -20\nWand -8 Besiegt!")
        values.update(changes)
        return StatusView(**values)

    def test_status_screen_fits_the_display_in_every_corner(self):
        for position in ((0, 0), (3, 0), (0, 5), (3, 5)):
            for enemy in ((0, 0), (3, 5)):
                self.screen.show_status(self.view(position=position, enemy_position=enemy))

    def test_status_screen_shows_name_hp_and_wrapped_text(self):
        self.screen.show_status(self.view(hp=82, max_hp=100, name="Rex"))
        texts = self.ev3.screen.texts()
        self.assertIn("Rex", texts)
        self.assertIn("HP 82/100", texts)
        self.assertEqual(texts[2:], ["Treffer!", "Volt -20", "Wand -8", "Besiegt!"])

    def test_longest_hp_text_fits_the_panel(self):
        self.screen.show_status(self.view(hp=100, max_hp=100))  # "HP 100/100": 10 Zeichen

    def test_hp_bar_scales_with_hp(self):
        def filled_width(hp):
            self.screen.show_status(self.view(hp=hp, max_hp=100))
            fills = [c for c in self.ev3.screen.calls if c[0] == "box" and c[5]]
            bar = [c for c in fills if c[2] == 38]  # innere Balkenfläche
            return bar[0][3] - bar[0][1] if bar else 0

        self.assertEqual(filled_width(0), 0)
        self.assertGreater(filled_width(100), filled_width(50))
        self.assertGreater(filled_width(1), 0)  # lebendig = mindestens 1 Pixel

    def test_all_grid_lines_are_equally_thin(self):
        self.screen.show_status(self.view())
        lines = [c for c in self.ev3.screen.calls if c[0] == "line"]
        self.assertEqual(len(lines), 5 + 7)  # 5 senkrechte, 7 waagerechte Linien
        self.assertEqual({c[5] for c in lines}, {1})

    def test_own_marker_filled_and_enemy_marker_hollow(self):
        self.screen.show_status(self.view(position=(1, 1), enemy_position=(1, 4)))
        circles = [c for c in self.ev3.screen.calls if c[0] == "circle"]
        self.assertEqual([(c[1], c[2], c[4]) for c in circles], [(34, 34, True), (34, 94, False)])

    def test_field_picker_fits_and_marks_allowed_fields(self):
        allowed = [(1, 1), (1, 2), (2, 1)]
        self.screen.show_field_picker((1, 1), (1, 4), allowed, cursor=(3, 5))
        dots = [c for c in self.ev3.screen.calls if c[0] == "box" and c[5]]
        self.assertEqual(len(dots), 2)  # (1,2) und (2,1); das eigene Feld trägt die Figur

    def test_menu_and_message_fit(self):
        self.screen.show_menu("Aktion waehlen", ["Rammen", "Wirbel", "Sirene", "Reparatur", "Warten"], 2)
        self.screen.show_message(["Verbindungsfehler", "MQTT-Broker nicht erreichbar"])
        self.screen.show_message(["GEWONNEN!", "", "Mitte = Ende"])


class FakeButtons:
    def pressed(self):
        return []


class MenuTest(unittest.TestCase):
    def make_menu(self, presses):
        """Ein ButtonMenu, das die vorgegebenen Tastendrücke nacheinander "drückt"."""
        ev3 = fake.FakeEv3()
        ev3.buttons = FakeButtons()
        menu = ev3_menu.ButtonMenu(ev3, ev3_screen.Ev3Screen(ev3))
        queue = list(presses)
        menu._wait_for_press = lambda: queue.pop(0)
        return menu

    def test_choose_moves_selection_and_wraps_around(self):
        B = fake.Button
        self.assertEqual(self.make_menu([B.DOWN, B.DOWN, B.CENTER]).choose("T", ["a", "b", "c"]), 2)
        self.assertEqual(self.make_menu([B.UP, B.CENTER]).choose("T", ["a", "b", "c"]), 2)
        self.assertEqual(self.make_menu([B.DOWN, B.DOWN, B.DOWN, B.CENTER]).choose("T", ["a", "b", "c"]), 0)

    def test_field_picker_moves_cursor_with_arrow_keys(self):
        B = fake.Button
        allowed = [(1, 1), (1, 2), (2, 2)]
        menu = self.make_menu([B.DOWN, B.RIGHT, B.CENTER])
        self.assertEqual(menu.choose_field((1, 1), (1, 4), allowed), (2, 2))

    def test_field_picker_ignores_confirm_on_forbidden_fields(self):
        B = fake.Button
        allowed = [(1, 1), (1, 2)]
        menu = self.make_menu([B.RIGHT, B.CENTER, B.LEFT, B.DOWN, B.CENTER])
        self.assertEqual(menu.choose_field((1, 1), (1, 4), allowed), (1, 2))

    def test_field_picker_can_stay_put(self):
        menu = self.make_menu([fake.Button.CENTER])
        self.assertEqual(menu.choose_field((1, 1), (1, 4), [(1, 1), (1, 2)]), (1, 1))

    def test_cursor_stops_at_the_board_edge(self):
        B = fake.Button
        menu = self.make_menu([B.UP, B.UP, B.UP, B.LEFT, B.LEFT, B.CENTER])
        allowed = [(0, 0), (1, 1)]
        self.assertEqual(menu.choose_field((1, 1), (3, 5), allowed), (0, 0))


if __name__ == "__main__":
    unittest.main()
