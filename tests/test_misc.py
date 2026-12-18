import unittest

from battle import PlannedAction
from messages import announcement, outcome
from battle import Battle
from moves import MOVES
from roster import create_fighters
from text_wrap import wrap_text


class WrapTextTest(unittest.TestCase):
    def test_short_text_stays_on_one_line(self):
        self.assertEqual(wrap_text("Daneben!", 21), ["Daneben!"])

    def test_wraps_at_word_boundary(self):
        self.assertEqual(wrap_text("Treffer! Volt -20 Besiegt!", 21), ["Treffer! Volt -20", "Besiegt!"])

    def test_overlong_word_is_cut(self):
        self.assertEqual(wrap_text("abcdefghij", 4), ["abcd"])

    def test_empty_text(self):
        self.assertEqual(wrap_text("", 10), [])


class RosterTest(unittest.TestCase):
    def test_two_fighters_with_matching_slots(self):
        fighters = create_fighters()
        self.assertEqual([fighter.slot for fighter in fighters], [0, 1])

    def test_every_fighter_has_a_heal_and_an_attack(self):
        for fighter in create_fighters():
            kinds = set(move.kind for move in fighter.moves)
            self.assertEqual(kinds, {"damage", "heal"})

    def test_move_names_fit_on_screen(self):
        for move in MOVES.values():
            self.assertLessEqual(len(move.name), 10)
            self.assertTrue(all(ord(c) < 128 for c in move.name))


class MessagesTest(unittest.TestCase):
    def setUp(self):
        self.fighters = create_fighters()
        self.battle = Battle(self.fighters, rng=_AlwaysHitRng())

    def test_attacker_sees_move_others_see_who_attacks(self):
        action = PlannedAction(self.fighters[0], MOVES["ram"])
        self.assertEqual(announcement(action, self.fighters[0]), "Rammen!")
        self.assertEqual(announcement(action, self.fighters[1]), "Rex nutzt Rammen")

    def test_outcome_texts(self):
        hit = self.battle.resolve(PlannedAction(self.fighters[0], MOVES["ram"]))
        self.assertEqual(outcome(hit), "Treffer! Volt -20")
        self.fighters[1].hp = 1
        kill = self.battle.resolve(PlannedAction(self.fighters[0], MOVES["ram"]))
        self.assertEqual(outcome(kill), "Treffer! Volt -1 Besiegt!")

    def test_heal_text(self):
        self.fighters[0].hp = 50
        heal = self.battle.resolve(PlannedAction(self.fighters[0], MOVES["repair"]))
        self.assertEqual(outcome(heal), "Rex +25 HP")

    def test_miss_text(self):
        self.battle = Battle(self.fighters, rng=_NeverHitRng())
        miss = self.battle.resolve(PlannedAction(self.fighters[0], MOVES["ram"]))
        self.assertEqual(outcome(miss), "Daneben!")


class _AlwaysHitRng:
    def randint(self, low, high):
        return 1 if low == 1 else 0  # Trefferwurf 1, Schwankung 0


class _NeverHitRng:
    def randint(self, low, high):
        return 101


if __name__ == "__main__":
    unittest.main()
