import unittest

from moves import get_move
from web.patterns import affected_fields, field_name


def zone(move_id, origin):
    return sorted(tuple(field) for field in affected_fields(get_move(move_id), origin))


class PatternTest(unittest.TestCase):
    def test_melee_hits_only_the_four_neighbours(self):
        self.assertEqual(zone("ram", (1, 3)), [(0, 3), (1, 2), (1, 4), (2, 3)])

    def test_area_includes_diagonals_but_not_the_own_field(self):
        whirl = zone("whirl", (1, 3))
        self.assertEqual(len(whirl), 8)
        self.assertNotIn((1, 3), whirl)
        self.assertIn((2, 4), whirl)

    def test_area_is_cut_at_the_board_edge(self):
        self.assertEqual(zone("whirl", (0, 0)), [(0, 1), (1, 0), (1, 1)])
        siren = zone("siren", (0, 0))
        self.assertEqual(len(siren), 8)  # 3x3 Felder im Eck, ohne das eigene
        self.assertNotIn((0, 0), siren)

    def test_line_goes_straight_and_stops_at_its_reach(self):
        self.assertEqual(zone("laser", (1, 1)), [(0, 1), (1, 0), (1, 2), (1, 3), (1, 4), (2, 1), (3, 1)])

    def test_heal_targets_only_oneself(self):
        self.assertEqual(zone("repair", (2, 2)), [(2, 2)])

    def test_zone_matches_the_rules(self):
        """Die Vorschau stimmt für jedes Feld mit `reaches` aus den Spielregeln überein."""
        for move_id in ("ram", "whirl", "siren", "laser"):
            move = get_move(move_id)
            for column in range(4):
                for row in range(6):
                    shown = set(zone(move_id, (column, row)))
                    rules = {(c, r) for c in range(4) for r in range(6)
                             if (c, r) != (column, row) and move.reaches((column, row), (c, r))}
                    self.assertEqual(shown, rules, (move_id, column, row))

    def test_field_names_like_on_a_chess_board(self):
        self.assertEqual([field_name(field) for field in ((0, 0), (3, 5), (1, 1))], ["A1", "D6", "B2"])


if __name__ == "__main__":
    unittest.main()
