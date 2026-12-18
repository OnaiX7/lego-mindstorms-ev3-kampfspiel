import unittest

import board
from battle import Battle
from config import WALL_DAMAGE
from moves import get_move
from roster import create_fighters
from tests.helpers import ScriptedRng


def make_battle(rng=None, rex_at=None, volt_at=None):
    fighters = create_fighters()
    if rex_at is not None:
        fighters[0].position = rex_at
    if volt_at is not None:
        fighters[1].position = volt_at
    return fighters, Battle(fighters, rng or ScriptedRng(0))


class StartingPositionTest(unittest.TestCase):
    def test_fighters_start_on_the_marked_fields_facing_each_other(self):
        rex, volt = create_fighters()
        self.assertEqual(rex.position, (1, 1))   # oberes Kreuz
        self.assertEqual(volt.position, (1, 4))  # unteres Kreuz
        self.assertEqual(rex.heading, board.SOUTH)
        self.assertEqual(volt.heading, board.NORTH)

    def test_starting_fields_lie_on_opposite_sides_of_the_midline(self):
        rex, volt = create_fighters()
        self.assertLess(rex.position[1], 3)
        self.assertGreaterEqual(volt.position[1], 3)


class TimelineTest(unittest.TestCase):
    def test_faster_fighter_starts(self):
        fighters, battle = make_battle()
        self.assertIs(battle.next_fighter(), fighters[1])  # Volt: Tempo 12 gegen 10

    def test_acting_pushes_the_fighter_back_on_the_timeline(self):
        fighters, battle = make_battle()
        volt = fighters[1]
        battle.end_turn(volt, get_move("ram"))
        self.assertEqual(volt.time, 10 * 100 // 12)
        self.assertIs(battle.next_fighter(), fighters[0])

    def test_heavy_moves_delay_longer_than_light_ones(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        battle.end_turn(rex, get_move("whirl"))
        heavy = rex.time
        rex.time = 0
        battle.end_turn(rex, get_move("siren"))
        self.assertGreater(heavy, rex.time)

    def test_waiting_is_the_cheapest_turn(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        battle.end_turn(rex, None)
        waited = rex.time
        for move in rex.moves:
            rex.time = 0
            battle.end_turn(rex, move)
            self.assertGreater(rex.time, waited)

    def test_fast_fighter_can_act_twice_in_a_row(self):
        fighters, battle = make_battle()
        rex, volt = fighters
        battle.end_turn(volt, None)       # Volt wartet nur: 6 * 100 // 12 = 50
        self.assertIs(battle.next_fighter(), rex)
        battle.end_turn(rex, get_move("whirl"))  # Rex: 14 * 100 // 10 = 140
        self.assertIs(battle.next_fighter(), volt)
        battle.end_turn(volt, None)       # Volt: 100
        self.assertIs(battle.next_fighter(), volt)


class MovementTest(unittest.TestCase):
    def test_reachable_fields_limited_by_move_points(self):
        fighters, battle = make_battle()
        rex_paths = battle.reachable_fields(fighters[0])
        self.assertTrue(all(len(path) <= 3 for path in rex_paths.values()))
        volt_paths = battle.reachable_fields(fighters[1])
        self.assertTrue(all(len(path) <= 2 for path in volt_paths.values()))
        self.assertIn((1, 1), rex_paths)  # stehen bleiben ist immer erlaubt

    def test_opponent_blocks_a_field(self):
        fighters, battle = make_battle(rex_at=(1, 2), volt_at=(1, 3))
        self.assertNotIn((1, 3), battle.reachable_fields(fighters[0]))

    def test_move_updates_position_heading_and_returns_legs(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        legs = battle.move(rex, [board.SOUTH, board.SOUTH])
        self.assertEqual(rex.position, (1, 3))
        self.assertEqual(rex.heading, board.SOUTH)
        self.assertEqual(legs, [[0, 350], [0, 350]])

    def test_move_with_turns(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        legs = battle.move(rex, [board.EAST, board.EAST, board.NORTH])
        self.assertEqual(rex.position, (3, 0))
        self.assertEqual(rex.heading, board.NORTH)
        self.assertEqual(legs, [[-90, 400], [0, 400], [-90, 350]])

    def test_staying_does_not_change_anything(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        self.assertEqual(battle.move(rex, []), [])
        self.assertEqual((rex.position, rex.heading), ((1, 1), board.SOUTH))

    def test_face_opponent_returns_turn_angle(self):
        fighters, battle = make_battle(rex_at=(0, 2), volt_at=(3, 2))
        rex = fighters[0]  # schaut nach Süden, der Gegner steht im Osten
        self.assertEqual(battle.face_opponent(rex), -90)
        self.assertEqual(rex.heading, board.EAST)
        self.assertEqual(battle.face_opponent(rex), 0)


class UsableMovesTest(unittest.TestCase):
    def ids(self, battle, fighter, position=None):
        return [move.id for move in battle.usable_moves(fighter, position)]

    def test_at_distance_three_in_line_only_laser_and_repair(self):
        fighters, battle = make_battle()
        self.assertEqual(self.ids(battle, fighters[1]), ["laser", "repair"])
        self.assertEqual(self.ids(battle, fighters[0]), ["repair"])

    def test_adjacent_enables_melee_and_area_moves(self):
        fighters, battle = make_battle(rex_at=(1, 3), volt_at=(1, 4))
        self.assertEqual(self.ids(battle, fighters[0]), ["ram", "whirl", "siren", "repair"])

    def test_diagonal_neighbor_is_not_melee_range(self):
        fighters, battle = make_battle(rex_at=(0, 3), volt_at=(1, 4))
        self.assertEqual(self.ids(battle, fighters[0]), ["whirl", "siren", "repair"])

    def test_position_can_be_hypothetical(self):
        fighters, battle = make_battle()
        self.assertIn("ram", self.ids(battle, fighters[0], position=(1, 3)))


class ResolveTest(unittest.TestCase):
    def test_hit_deals_move_power(self):
        fighters, battle = make_battle(rex_at=(1, 3), volt_at=(1, 4))
        result = battle.resolve(fighters[0], get_move("whirl"))
        self.assertEqual(result.amount, 24)
        self.assertIs(result.target, fighters[1])
        self.assertEqual(fighters[1].hp, 90 - 24)

    def test_damage_varies_around_power(self):
        fighters, battle = make_battle(rng=ScriptedRng(3), rex_at=(1, 3), volt_at=(1, 4))
        self.assertEqual(battle.resolve(fighters[0], get_move("whirl")).amount, 27)

    def test_damage_never_exceeds_remaining_hp(self):
        fighters, battle = make_battle(rex_at=(1, 3), volt_at=(1, 4))
        fighters[1].hp = 5
        result = battle.resolve(fighters[0], get_move("whirl"))
        self.assertEqual(result.amount, 5)
        self.assertTrue(result.target_defeated)

    def test_heal_targets_self_and_is_capped(self):
        fighters, battle = make_battle()
        rex = fighters[0]
        rex.hp = rex.max_hp - 10
        result = battle.resolve(rex, get_move("repair"))
        self.assertIs(result.target, rex)
        self.assertEqual(result.amount, 10)
        self.assertEqual(rex.hp, rex.max_hp)

    def test_knockback_pushes_target_away_from_attacker(self):
        fighters, battle = make_battle(rex_at=(1, 2), volt_at=(1, 3))
        volt = fighters[1]
        result = battle.resolve(fighters[0], get_move("ram"))
        self.assertEqual(volt.position, (1, 4))
        self.assertEqual(volt.heading, board.SOUTH)
        self.assertEqual(result.push_legs, [[180, 350]])  # Volt schaute nach Norden
        self.assertEqual(result.wall_damage, 0)

    def test_knockback_into_wall_causes_extra_damage_and_no_movement(self):
        fighters, battle = make_battle(rex_at=(1, 4), volt_at=(1, 5))
        volt = fighters[1]
        result = battle.resolve(fighters[0], get_move("ram"))
        self.assertEqual(volt.position, (1, 5))
        self.assertEqual(result.push_legs, [])
        self.assertEqual(result.wall_damage, WALL_DAMAGE)
        self.assertEqual(volt.hp, 90 - 20 - WALL_DAMAGE)

    def test_knockback_sideways(self):
        fighters, battle = make_battle(rex_at=(1, 2), volt_at=(2, 2))
        result = battle.resolve(fighters[0], get_move("ram"))
        self.assertEqual(fighters[1].position, (3, 2))
        self.assertEqual(fighters[1].heading, board.EAST)
        self.assertEqual(result.push_legs, [[90, 400]])  # von Norden nach Osten: rechts

    def test_defeated_target_is_not_pushed(self):
        fighters, battle = make_battle(rex_at=(1, 2), volt_at=(1, 3))
        fighters[1].hp = 10
        result = battle.resolve(fighters[0], get_move("ram"))
        self.assertTrue(result.target_defeated)
        self.assertEqual(fighters[1].position, (1, 3))
        self.assertEqual(result.push_legs, [])

    def test_moves_without_knockback_do_not_push(self):
        fighters, battle = make_battle(rex_at=(1, 3), volt_at=(1, 4))
        battle.resolve(fighters[0], get_move("whirl"))
        self.assertEqual(fighters[1].position, (1, 4))

    def test_winner(self):
        fighters, battle = make_battle()
        self.assertIsNone(battle.winner())
        fighters[1].hp = 0
        self.assertIs(battle.winner(), fighters[0])
        fighters[1].hp = 1
        fighters[0].hp = 0
        self.assertIs(battle.winner(), fighters[1])

    def test_opponent_of(self):
        fighters, battle = make_battle()
        self.assertIs(battle.opponent_of(fighters[0]), fighters[1])
        self.assertIs(battle.opponent_of(fighters[1]), fighters[0])


if __name__ == "__main__":
    unittest.main()
