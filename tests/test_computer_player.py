import random
import unittest

import board
from battle import Battle
from computer_player import ComputerBody
from config import COMPUTER_ACTION_PAUSE_MS
from game import Game
from roster import create_fighters
from tests.helpers import ScriptedRng


def no_pause(milliseconds):
    pass


def make_computer(rng=None, fighter_index=1, rex_at=None, volt_at=None, pause=no_pause):
    """Der Computer spielt standardmäßig Volt (Slot 1)."""
    fighters = create_fighters()
    if rex_at is not None:
        fighters[0].position = rex_at
    if volt_at is not None:
        fighters[1].position = volt_at
    battle = Battle(fighters, ScriptedRng(0))
    fighter = fighters[fighter_index]
    return fighters, battle, ComputerBody(fighter, battle, pause, rng or ScriptedRng())


def decide(computer, battle, fighter):
    """Ein kompletter Entschluss: Zielfeld und Fähigkeit (Name oder 'Warten')."""
    paths = battle.reachable_fields(fighter)
    enemy = battle.opponent_of(fighter)
    destination = computer.choose_destination(fighter.position, enemy.position, sorted(paths))
    fighter.position = destination
    usable = battle.usable_moves(fighter)
    index = computer.choose_move([m.name for m in usable] + ["Warten"])
    return destination, (usable[index].id if index < len(usable) else "wait")


class ComputerBodyTest(unittest.TestCase):
    def test_attacks_with_the_strongest_move_in_reach(self):
        # Rex (1,3) neben Volt (1,4): Rammen 20, Wirbel nicht, Sirene 10 -> Volt wählt Rammen
        fighters, battle, computer = make_computer(ScriptedRng(1), rex_at=(1, 3))
        destination, move = decide(computer, battle, fighters[1])
        self.assertEqual(move, "ram")

    def test_moves_to_a_field_that_allows_an_attack(self):
        # Von (3,5) aus erreicht Volt Rex (1,2) mit nichts. Zwei Schritte nach links ergeben
        # auf (1,5) eine Laserlinie (gleiche Spalte, Abstand 3) -- besser als Sirene auf (3,3).
        fighters, battle, computer = make_computer(ScriptedRng(1), rex_at=(1, 2), volt_at=(3, 5))
        self.assertEqual([m.id for m in battle.usable_moves(fighters[1])], ["repair"])
        destination, move = decide(computer, battle, fighters[1])
        self.assertEqual((destination, move), ((1, 5), "laser"))

    def test_advances_when_no_attack_is_possible_yet(self):
        fighters, battle, computer = make_computer(ScriptedRng(1), rex_at=(0, 0), volt_at=(3, 5))
        before = board.distance((3, 5), (0, 0))
        destination, move = decide(computer, battle, fighters[1])
        self.assertEqual(move, "wait")
        self.assertLess(board.distance(destination, (0, 0)), before)

    def test_hurt_computer_heals_and_stays_put(self):
        fighters, battle, computer = make_computer(ScriptedRng(1), rex_at=(1, 3))
        fighters[1].hp = 10
        destination, move = decide(computer, battle, fighters[1])
        self.assertEqual((destination, move), ((1, 4), "repair"))

    def test_hurt_computer_attacks_when_heal_roll_fails(self):
        fighters, battle, computer = make_computer(ScriptedRng(100, 1), rex_at=(1, 3))
        fighters[1].hp = 10
        _, move = decide(computer, battle, fighters[1])
        self.assertEqual(move, "ram")

    def test_healthy_computer_rolls_only_for_smartness(self):
        rng = ScriptedRng(1)
        fighters, battle, computer = make_computer(rng, rex_at=(1, 3))
        decide(computer, battle, fighters[1])
        self.assertEqual(rng.unused, 0)  # kein Würfelwurf fürs Heilen

    def test_sometimes_picks_a_random_attack(self):
        fighters, battle, computer = make_computer(ScriptedRng(100, 0), rex_at=(1, 3))
        _, move = decide(computer, battle, fighters[1])
        self.assertEqual(move, "ram")  # erster einsetzbarer Angriff: Rammen

    def test_never_heals_at_full_hp(self):
        random.seed(1)
        fighters = create_fighters()
        battle = Battle(fighters)
        computer = ComputerBody(fighters[1], battle, no_pause)
        for _ in range(300):
            fighters[1].position, fighters[0].position = (1, 4), (1, 3)
            _, move = decide(computer, battle, fighters[1])
            self.assertNotEqual(move, "repair")

    def test_walking_and_acting_take_time_instead_of_moving(self):
        pauses = []
        _, _, computer = make_computer(pause=pauses.append)
        computer.walk([[0, 350]])
        computer.perform("ram")
        computer.turn(90)
        self.assertEqual(pauses, [COMPUTER_ACTION_PAUSE_MS] * 2)

    def test_computer_ignores_display_calls(self):
        _, _, computer = make_computer()
        computer.show_status(None)
        computer.show_result(True)

    def test_computer_vs_computer_always_finishes(self):
        for seed in range(100):
            random.seed(seed)
            battle = Battle(create_fighters())
            bodies = [ComputerBody(fighter, battle, no_pause) for fighter in battle.fighters]
            Game(battle, bodies).play()
            self.assertIsNotNone(battle.winner())


if __name__ == "__main__":
    unittest.main()
