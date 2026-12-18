import unittest

from moves import MOVES, Pattern, get_move


class MoveReachTest(unittest.TestCase):
    def test_melee_hits_only_orthogonal_neighbors(self):
        ram = get_move("ram")
        for target in ((1, 0), (1, 2), (0, 1), (2, 1)):
            self.assertTrue(ram.reaches((1, 1), target), target)
        for target in ((0, 0), (2, 2), (1, 3), (1, 1)):
            self.assertFalse(ram.reaches((1, 1), target), target)

    def test_line_needs_same_row_or_column_within_reach(self):
        laser = get_move("laser")  # Reichweite 3
        self.assertTrue(laser.reaches((1, 1), (1, 4)))
        self.assertTrue(laser.reaches((0, 2), (3, 2)))
        self.assertFalse(laser.reaches((1, 0), (1, 4)))  # 4 Felder: zu weit
        self.assertFalse(laser.reaches((1, 1), (2, 2)))  # nicht in einer Linie
        self.assertFalse(laser.reaches((1, 1), (1, 1)))

    def test_area_includes_diagonals_up_to_reach(self):
        whirl = get_move("whirl")  # Umkreis 1
        self.assertTrue(whirl.reaches((1, 1), (2, 2)))
        self.assertTrue(whirl.reaches((1, 1), (1, 2)))
        self.assertFalse(whirl.reaches((1, 1), (1, 3)))
        siren = get_move("siren")  # Umkreis 2
        self.assertTrue(siren.reaches((1, 1), (3, 3)))
        self.assertFalse(siren.reaches((1, 1), (1, 4)))

    def test_heal_always_applies_to_self(self):
        repair = get_move("repair")
        self.assertTrue(repair.is_heal)
        self.assertTrue(repair.reaches((0, 0), (3, 5)))

    def test_only_repair_is_a_heal(self):
        self.assertEqual([m.id for m in MOVES.values() if m.is_heal], ["repair"])
        self.assertTrue(all(m.pattern != Pattern.SELF for m in MOVES.values() if m.id != "repair"))

    def test_names_fit_the_panel_and_are_ascii(self):
        for move in MOVES.values():
            self.assertLessEqual(len(move.name), 10)
            self.assertTrue(all(ord(c) < 128 for c in move.name))


if __name__ == "__main__":
    unittest.main()
