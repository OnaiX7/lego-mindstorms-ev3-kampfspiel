import unittest

from battle import Battle, PlannedAction
from moves import get_move
from roster import create_fighters


class ScriptedRng:
    """Liefert vorgegebene Zufallswerte in fester Reihenfolge."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, low, high):
        return self._values.pop(0)


def make_battle(rng=None):
    fighters = create_fighters()
    return fighters, Battle(fighters, rng or ScriptedRng())


class BattleTest(unittest.TestCase):
    def test_hit_deals_move_power_without_variation(self):
        fighters, battle = make_battle(ScriptedRng(1, 0))
        result = battle.resolve(PlannedAction(fighters[0], get_move("ram")))
        self.assertTrue(result.hit)
        self.assertEqual(result.amount, 20)
        self.assertIs(result.target, fighters[1])
        self.assertEqual(fighters[1].hp, fighters[1].max_hp - 20)

    def test_miss_when_roll_exceeds_accuracy(self):
        fighters, battle = make_battle(ScriptedRng(100))
        result = battle.resolve(PlannedAction(fighters[0], get_move("whirl")))  # 70 %
        self.assertFalse(result.hit)
        self.assertEqual(fighters[1].hp, fighters[1].max_hp)

    def test_damage_never_exceeds_remaining_hp(self):
        fighters, battle = make_battle(ScriptedRng(1, 0))
        fighters[1].hp = 5
        result = battle.resolve(PlannedAction(fighters[0], get_move("ram")))
        self.assertEqual(result.amount, 5)
        self.assertEqual(fighters[1].hp, 0)
        self.assertTrue(result.target_defeated)

    def test_heal_targets_self_and_is_capped_at_max_hp(self):
        fighters, battle = make_battle()
        fighters[0].hp = fighters[0].max_hp - 10
        result = battle.resolve(PlannedAction(fighters[0], get_move("repair")))
        self.assertIs(result.target, fighters[0])
        self.assertEqual(result.amount, 10)
        self.assertEqual(fighters[0].hp, fighters[0].max_hp)

    def test_faster_fighter_acts_first(self):
        fighters, battle = make_battle(ScriptedRng(0, 0))
        slow, fast = fighters  # Rex 12, Volt 18
        actions = [PlannedAction(slow, get_move("ram")), PlannedAction(fast, get_move("ram"))]
        self.assertIs(battle.order_by_speed(actions)[0].fighter, fast)

    def test_tie_is_decided_by_random_roll(self):
        fighters, battle = make_battle(ScriptedRng(50, 10))
        fighters[1].speed = fighters[0].speed
        actions = [PlannedAction(f, get_move("ram")) for f in fighters]
        self.assertIs(battle.order_by_speed(actions)[0].fighter, fighters[1])

    def test_opponent_of(self):
        fighters, battle = make_battle()
        self.assertIs(battle.opponent_of(fighters[0]), fighters[1])
        self.assertIs(battle.opponent_of(fighters[1]), fighters[0])

    def test_winner(self):
        fighters, battle = make_battle()
        self.assertIsNone(battle.winner())
        fighters[1].hp = 0
        self.assertIs(battle.winner(), fighters[0])
        fighters[1].hp = 1
        fighters[0].hp = 0
        self.assertIs(battle.winner(), fighters[1])


if __name__ == "__main__":
    unittest.main()
