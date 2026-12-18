import unittest

import board
from board import EAST, NORTH, SOUTH, WEST


class BoardTest(unittest.TestCase):
    def test_board_is_4_columns_by_6_rows(self):
        self.assertTrue(board.is_on_board((0, 0)))
        self.assertTrue(board.is_on_board((3, 5)))
        self.assertFalse(board.is_on_board((4, 0)))
        self.assertFalse(board.is_on_board((0, 6)))
        self.assertFalse(board.is_on_board((-1, 2)))

    def test_step_follows_the_picture(self):
        self.assertEqual(board.step((1, 1), NORTH), (1, 0))
        self.assertEqual(board.step((1, 1), SOUTH), (1, 2))
        self.assertEqual(board.step((1, 1), EAST), (2, 1))
        self.assertEqual(board.step((1, 1), WEST), (0, 1))

    def test_turn_angles(self):
        self.assertEqual(board.turn_angle(NORTH, NORTH), 0)
        self.assertEqual(board.turn_angle(NORTH, EAST), 90)    # nach rechts
        self.assertEqual(board.turn_angle(NORTH, WEST), -90)   # nach links
        self.assertEqual(board.turn_angle(NORTH, SOUTH), 180)
        self.assertEqual(board.turn_angle(SOUTH, EAST), -90)   # Blick nach unten: Osten ist links
        self.assertEqual(board.turn_angle(EAST, NORTH), -90)
        self.assertEqual(board.turn_angle(WEST, NORTH), 90)

    def test_distance(self):
        self.assertEqual(board.distance((1, 1), (1, 4)), 3)
        self.assertEqual(board.distance((0, 0), (2, 3)), 5)

    def test_heading_towards_uses_dominant_axis(self):
        self.assertEqual(board.heading_towards((1, 1), (1, 4)), SOUTH)
        self.assertEqual(board.heading_towards((1, 4), (1, 1)), NORTH)
        self.assertEqual(board.heading_towards((0, 2), (3, 2)), EAST)
        self.assertEqual(board.heading_towards((3, 2), (0, 3)), WEST)

    def test_pitch_includes_tape(self):
        self.assertEqual(board.pitch_mm(EAST), 400)   # 35 cm Feld + 5 cm Band
        self.assertEqual(board.pitch_mm(WEST), 400)
        self.assertEqual(board.pitch_mm(NORTH), 350)  # 30 cm Feld + 5 cm Band
        self.assertEqual(board.pitch_mm(SOUTH), 350)

    def test_reachable_paths_respect_steps_and_edges(self):
        paths = board.reachable_paths((0, 0), 2, blocked=(9, 9))
        self.assertEqual(sorted(paths), [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 0)])
        self.assertEqual(len(paths[(1, 1)]), 2)
        self.assertEqual(paths[(0, 0)], [])

    def test_blocked_field_cannot_be_entered_or_passed(self):
        paths = board.reachable_paths((1, 1), 2, blocked=(1, 2))
        self.assertNotIn((1, 2), paths)
        self.assertNotIn((1, 3), paths)  # nur über das blockierte Feld in 2 Schritten erreichbar
        self.assertIn((2, 2), paths)     # Umweg um das blockierte Feld herum

    def test_paths_lead_to_their_destination(self):
        start = (1, 1)
        for destination, headings in board.reachable_paths(start, 3, blocked=(1, 4)).items():
            position = start
            for heading in headings:
                position = board.step(position, heading)
            self.assertEqual(position, destination)
            self.assertLessEqual(len(headings), 3)

    def test_legs_for_a_path(self):
        legs = board.legs_for(SOUTH, [SOUTH, EAST, EAST])
        self.assertEqual(legs, [[0, 350], [-90, 400], [0, 400]])

    def test_legs_for_empty_path(self):
        self.assertEqual(board.legs_for(NORTH, []), [])


if __name__ == "__main__":
    unittest.main()
