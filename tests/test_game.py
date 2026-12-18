import random
import unittest

from battle import Battle
from game import Game
from roster import create_fighters
from tools.console_body import ConsoleBody
from tools.simulate import build_bodies


class RecordingBody(ConsoleBody):
    """Wie ConsoleBody, merkt sich aber das Ergebnis."""

    def __init__(self):
        ConsoleBody.__init__(self, "test", verbose=False)
        self.results = []
        self.performed = []

    def show_result(self, has_won):
        self.results.append(has_won)

    def perform(self, move_id):
        self.performed.append(move_id)


def play(team_size, seed):
    random.seed(seed)
    fighters = create_fighters(team_size)
    bodies = [RecordingBody() for _ in fighters]
    battle = Battle(fighters)
    Game(fighters, bodies, battle).play()
    return fighters, bodies, battle


class GameTest(unittest.TestCase):
    def test_games_always_finish_with_one_winning_team(self):
        for team_size in (1, 2):
            for seed in range(100):
                fighters, bodies, battle = play(team_size, seed)
                winner = battle.winning_team()
                self.assertIsNotNone(winner)
                for fighter, body in zip(fighters, bodies):
                    self.assertEqual(body.results, [fighter.team == winner])

    def test_every_fighter_has_hp_in_range(self):
        fighters, _, _ = play(2, seed=1)
        for fighter in fighters:
            self.assertTrue(0 <= fighter.hp <= fighter.max_hp)

    def test_full_game_through_protocol_layer(self):
        for team_size in (1, 2):
            random.seed(team_size)
            fighters = create_fighters(team_size)
            bodies = build_bodies(fighters, human=False, verbose=False)
            battle = Battle(fighters)
            Game(fighters, bodies, battle).play()
            self.assertIsNotNone(battle.winning_team())


if __name__ == "__main__":
    unittest.main()
