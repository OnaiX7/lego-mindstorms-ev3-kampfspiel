import unittest

from fighter import Fighter
from moves import MOVES
from roster import create_fighters
from text_wrap import wrap_text
from messages import announcement


class WrapTextTest(unittest.TestCase):
    def test_short_text_stays_on_one_line(self):
        self.assertEqual(wrap_text("Daneben!", 21), ["Daneben!"])

    def test_wraps_at_word_boundary(self):
        self.assertEqual(wrap_text("Treffer! Bruno -20 Besiegt!", 21), ["Treffer! Bruno -20", "Besiegt!"])

    def test_overlong_word_is_cut(self):
        self.assertEqual(wrap_text("abcdefghij", 4), ["abcd"])

    def test_empty_text(self):
        self.assertEqual(wrap_text("", 10), [])


class RosterTest(unittest.TestCase):
    def test_team_assignment(self):
        self.assertEqual([f.team for f in create_fighters(1)], [0, 1])
        self.assertEqual([f.team for f in create_fighters(2)], [0, 0, 1, 1])

    def test_slots_match_index(self):
        for team_size in (1, 2):
            for index, fighter in enumerate(create_fighters(team_size)):
                self.assertEqual(fighter.slot, index)

    def test_every_fighter_has_a_heal_and_an_attack(self):
        kinds = set(move.kind for fighter in create_fighters(2) for move in fighter.moves)
        self.assertEqual(kinds, {"damage", "heal"})

    def test_move_names_fit_on_screen(self):
        for move in MOVES.values():
            self.assertLessEqual(len(move.name), 10)
            self.assertTrue(all(ord(c) < 128 for c in move.name))


class AnnouncementTest(unittest.TestCase):
    def test_attacker_sees_move_others_see_who_attacks(self):
        from battle import PlannedAction
        fighters = create_fighters(1)
        action = PlannedAction(fighters[0], MOVES["ram"], fighters[1])
        self.assertEqual(announcement(action, fighters[0]), "Rammen!")
        self.assertEqual(announcement(action, fighters[1]), "Rex nutzt Rammen")


if __name__ == "__main__":
    unittest.main()
