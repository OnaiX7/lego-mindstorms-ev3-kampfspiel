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


def make_battle(team_size=1, rng=None):
    fighters = create_fighters(team_size)
    return fighters, Battle(fighters, rng or ScriptedRng())


class BattleTest(unittest.TestCase):
    def test_hit_deals_move_power_without_variation(self):
        fighters, battle = make_battle(rng=ScriptedRng(1, 0))
        action = PlannedAction(fighters[0], get_move("ram"), fighters[1])
        result = battle.resolve(action)
        self.assertTrue(result.hit)
        self.assertEqual(result.amount, 20)
        self.assertEqual(fighters[1].hp, fighters[1].max_hp - 20)

    def test_miss_when_roll_exceeds_accuracy(self):
        fighters, battle = make_battle(rng=ScriptedRng(100))
        action = PlannedAction(fighters[0], get_move("whirl"), fighters[1])  # 70 %
        result = battle.resolve(action)
        self.assertFalse(result.hit)
        self.assertEqual(fighters[1].hp, fighters[1].max_hp)

    def test_damage_never_exceeds_remaining_hp(self):
        fighters, battle = make_battle(rng=ScriptedRng(1, 0))
        fighters[1].hp = 5
        result = battle.resolve(PlannedAction(fighters[0], get_move("ram"), fighters[1]))
        self.assertEqual(result.amount, 5)
        self.assertEqual(fighters[1].hp, 0)
        self.assertTrue(result.target_defeated)

    def test_heal_is_capped_at_max_hp(self):
        fighters, battle = make_battle()
        fighters[0].hp = fighters[0].max_hp - 10
        result = battle.resolve(PlannedAction(fighters[0], get_move("repair"), fighters[0]))
        self.assertEqual(result.amount, 10)
        self.assertEqual(fighters[0].hp, fighters[0].max_hp)

    def test_defeated_target_is_replaced_by_living_enemy(self):
        fighters, battle = make_battle(team_size=2, rng=ScriptedRng(1, 0))
        fighters[2].hp = 0
        action = PlannedAction(fighters[0], get_move("ram"), fighters[2])
        result = battle.resolve(action)
        self.assertIs(result.target, fighters[3])

    def test_no_target_left_means_no_damage(self):
        fighters, battle = make_battle()
        fighters[1].hp = 0
        result = battle.resolve(PlannedAction(fighters[0], get_move("ram"), fighters[1]))
        self.assertIsNone(result.target)
        self.assertFalse(result.hit)

    def test_faster_fighter_acts_first(self):
        fighters, battle = make_battle(rng=ScriptedRng(0, 0))
        slow, fast = fighters[0], fighters[1]  # Rex 12, Volt 18
        actions = [PlannedAction(slow, get_move("ram"), fast), PlannedAction(fast, get_move("ram"), slow)]
        ordered = battle.order_by_speed(actions)
        self.assertIs(ordered[0].fighter, fast)

    def test_winning_team(self):
        fighters, battle = make_battle(team_size=2)
        self.assertIsNone(battle.winning_team())
        fighters[2].hp = 0
        self.assertIsNone(battle.winning_team())
        fighters[3].hp = 0
        self.assertEqual(battle.winning_team(), 0)

    def test_enemies_exclude_own_team(self):
        fighters, battle = make_battle(team_size=2)
        enemies = battle.living_enemies_of(fighters[0])
        self.assertEqual([f.slot for f in enemies], [2, 3])


if __name__ == "__main__":
    unittest.main()
