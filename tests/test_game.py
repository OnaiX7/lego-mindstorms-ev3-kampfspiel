import random
import unittest

import board
from battle import Battle
from config import OUTCOME_PAUSE_MS
from game import Game
from roster import create_fighters
from tests.helpers import ScriptedBody, ScriptedRng, ScriptExhausted
from tools.console_body import ConsoleBody
from tools.simulate import build_bodies


def start_game(rex_body, volt_body, pauses=None):
    fighters = create_fighters()
    battle = Battle(fighters, ScriptedRng(*([0] * 50)))
    pause = pauses.append if pauses is not None else (lambda milliseconds: None)
    return fighters, battle, Game(battle, [rex_body, volt_body], pause)


class ScriptedGameTest(unittest.TestCase):
    def test_volt_acts_first_and_wins_with_laser_from_afar(self):
        rex_body = ScriptedBody()
        volt_body = ScriptedBody(destinations=[(1, 4)], moves=[0])  # bleibt stehen, Laser
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[0].hp = 18  # genau ein Laser

        game.play()

        self.assertIs(battle.winner(), fighters[1])
        self.assertEqual(volt_body.calls[0][0], "destination")
        self.assertEqual(volt_body.calls[1], ("move", ["Laser", "Reparatur", "Warten"], 0))
        self.assertIn(("perform", "laser"), volt_body.calls)
        self.assertEqual(volt_body.calls[-1], ("result", True))
        self.assertEqual(rex_body.calls, [("result", False)])  # Rex kam nie dran

    def test_walking_then_attacking(self):
        # Volt wartet; Rex läuft zwei Felder nach unten und rammt Volt (20 HP) aus dem Spiel.
        rex_body = ScriptedBody(destinations=[(1, 3)], moves=[0])
        volt_body = ScriptedBody(destinations=[(1, 4)], moves=[2])
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[1].hp = 20

        game.play()

        self.assertIs(battle.winner(), fighters[0])
        self.assertEqual(volt_body.calls[1], ("move", ["Laser", "Reparatur", "Warten"], 2))
        self.assertEqual([c for c in rex_body.calls if c[0] == "walk"], [("walk", [[0, 350], [0, 350]])])
        self.assertIn(("perform", "ram"), rex_body.calls)
        self.assertEqual(rex_body.calls[-1], ("result", True))
        self.assertEqual(fighters[0].position, (1, 3))
        self.assertFalse([c for c in volt_body.calls if c[0] == "walk"])  # Besiegte werden nicht geschleudert

    def test_attacker_turns_towards_the_opponent_before_acting(self):
        rex_body = ScriptedBody(destinations=[(1, 1)], moves=[0])  # Sirene
        volt_body = ScriptedBody(destinations=[(3, 1)], moves=[3])  # Laser, Sirene, Reparatur, Warten
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[1].position = (3, 1)  # gleiche Zeile, Rex schaut aber nach Süden
        fighters[1].hp = 10

        game.play()

        self.assertEqual(rex_body.calls[1], ("move", ["Sirene", "Reparatur", "Warten"], 0))
        self.assertIn(("turn", -90), rex_body.calls)  # von Süden nach Osten: links
        self.assertLess(rex_body.calls.index(("turn", -90)), rex_body.calls.index(("perform", "siren")))
        self.assertEqual(fighters[0].heading, board.EAST)

    def test_heal_does_not_turn_the_robot(self):
        rex_body = ScriptedBody(destinations=[(1, 1)], moves=[0])  # Reparatur
        volt_body = ScriptedBody(destinations=[(1, 4)], moves=[2])  # wartet
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[0].hp = 50

        with self.assertRaises(ScriptExhausted):  # nach Rex' Zug ist Volt wieder dran
            game.play()

        self.assertEqual(fighters[0].hp, 75)
        self.assertIn(("perform", "repair"), rex_body.calls)
        self.assertFalse([c for c in rex_body.calls if c[0] == "turn"])

    def test_destination_outside_allowed_fields_means_staying(self):
        rex_body = ScriptedBody(destinations=[(3, 5)], moves=[1])  # unerreichbar, dann Warten
        volt_body = ScriptedBody(destinations=[(1, 4), (1, 4)], moves=[2, 0])  # wartet, dann Laser
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[0].hp = 18

        game.play()

        self.assertEqual(fighters[0].position, (1, 1))
        self.assertEqual(rex_body.calls[1], ("move", ["Reparatur", "Warten"], 1))
        self.assertFalse([c for c in rex_body.calls if c[0] == "walk"])

    def test_each_attack_is_followed_by_a_pause(self):
        pauses = []
        volt_body = ScriptedBody(destinations=[(1, 4)], moves=[0])
        fighters, battle, game = start_game(ScriptedBody(), volt_body, pauses)
        fighters[0].hp = 18
        game.play()
        self.assertEqual(pauses, [OUTCOME_PAUSE_MS])

    def test_status_shows_both_positions_and_turn_banner(self):
        rex_body = ScriptedBody()
        volt_body = ScriptedBody(destinations=[(1, 4)], moves=[0])
        fighters, battle, game = start_game(rex_body, volt_body)
        fighters[0].hp = 18
        game.play()
        first = rex_body.statuses[0]
        self.assertEqual((first.name, first.position, first.enemy_position), ("Rex", (1, 1), (1, 4)))
        self.assertEqual(rex_body.statuses[1].text, "Volt ist dran")
        self.assertEqual(volt_body.statuses[1].text, "Dein Zug!")


class RandomGameTest(unittest.TestCase):
    def test_random_games_always_finish_with_one_winner(self):
        for seed in range(15):  # Zufallsspieler brauchen im Schnitt über 1000 Züge
            random.seed(seed)
            battle = Battle(create_fighters())
            Game(battle, [ConsoleBody("a", verbose=False), ConsoleBody("b", verbose=False)]).play()
            winner = battle.winner()
            self.assertIsNotNone(winner)
            self.assertFalse(battle.opponent_of(winner).is_alive)
            for fighter in battle.fighters:
                self.assertTrue(0 <= fighter.hp <= fighter.max_hp)
                self.assertTrue(board.is_on_board(fighter.position))

    def test_fighters_never_share_a_field(self):
        class Watcher(ConsoleBody):
            def __init__(self, battle):
                ConsoleBody.__init__(self, "w", verbose=False)
                self.battle = battle

            def show_status(self, view):
                first, second = self.battle.fighters
                assert first.position != second.position

        for seed in range(10):
            random.seed(seed)
            battle = Battle(create_fighters())
            Game(battle, [Watcher(battle), ConsoleBody("b", verbose=False)]).play()

    def test_full_game_through_protocol_layer(self):
        for seed in range(5):
            random.seed(seed)
            battle = Battle(create_fighters())
            Game(battle, build_bodies(battle, human=False, verbose=False)).play()
            self.assertIsNotNone(battle.winner())

    def test_full_game_against_computer(self):
        for seed in range(20):
            random.seed(seed)
            battle = Battle(create_fighters())
            Game(battle, build_bodies(battle, human=False, verbose=False, solo=True)).play()
            self.assertIsNotNone(battle.winner())


if __name__ == "__main__":
    unittest.main()
