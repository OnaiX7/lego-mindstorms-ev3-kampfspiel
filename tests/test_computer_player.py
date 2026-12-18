import random
import unittest

from battle import Battle
from computer_player import ComputerBody
from config import COMPUTER_ACTION_PAUSE_MS
from game import Game
from moves import MoveKind
from roster import create_fighters
from tests.helpers import ScriptedRng

HEAL, STRONGEST_REX, STRONGEST_VOLT = 3, 1, 1  # Index in fighter.moves (Rex: Wirbel, Volt: Laser)


def no_pause(milliseconds):
    pass


def make_computer(fighter_index=0, rng=None, pause=no_pause):
    fighter = create_fighters()[fighter_index]
    return fighter, ComputerBody(fighter, pause, rng or ScriptedRng())


def names_of(fighter):
    return [move.name for move in fighter.moves]


class ComputerBodyTest(unittest.TestCase):
    def test_hurt_computer_heals_when_chance_succeeds(self):
        fighter, computer = make_computer(rng=ScriptedRng(1))
        fighter.hp = 20
        self.assertEqual(computer.choose_move(names_of(fighter)), HEAL)

    def test_hurt_computer_attacks_when_heal_chance_fails(self):
        rng = ScriptedRng(100, 1)  # kein Heilen, dafür "schlau"
        fighter, computer = make_computer(rng=rng)
        fighter.hp = 20
        self.assertEqual(computer.choose_move(names_of(fighter)), STRONGEST_REX)

    def test_healthy_computer_never_asks_about_healing(self):
        rng = ScriptedRng(1)  # nur ein Würfelwurf: der für "schlau"
        fighter, computer = make_computer(rng=rng)
        self.assertEqual(computer.choose_move(names_of(fighter)), STRONGEST_REX)
        self.assertEqual(rng.unused, 0)

    def test_picks_attack_with_best_expected_damage(self):
        fighter, computer = make_computer(fighter_index=1, rng=ScriptedRng(1))
        self.assertEqual(fighter.moves[computer.choose_move(names_of(fighter))].id, "laser")

    def test_sometimes_picks_a_random_attack(self):
        fighter, computer = make_computer(rng=ScriptedRng(100, 0))  # nicht schlau, erster Angriff
        self.assertEqual(fighter.moves[computer.choose_move(names_of(fighter))].id, "ram")

    def test_never_heals_at_full_hp(self):
        random.seed(1)
        fighter = create_fighters()[0]
        computer = ComputerBody(fighter, no_pause)
        for _ in range(500):
            move = fighter.moves[computer.choose_move(names_of(fighter))]
            self.assertEqual(move.kind, MoveKind.DAMAGE)

    def test_performing_waits_instead_of_moving(self):
        pauses = []
        _, computer = make_computer(pause=pauses.append)
        computer.perform("ram")
        self.assertEqual(pauses, [COMPUTER_ACTION_PAUSE_MS])

    def test_computer_ignores_status_and_result(self):
        _, computer = make_computer()
        computer.show_status("Rex", 1, 2, "x")
        computer.show_result(True)

    def test_computer_vs_computer_always_finishes(self):
        for seed in range(100):
            random.seed(seed)
            battle = Battle(create_fighters())
            bodies = [ComputerBody(fighter, no_pause) for fighter in battle.fighters]
            Game(battle, bodies).play()
            self.assertIsNotNone(battle.winner())


if __name__ == "__main__":
    unittest.main()
