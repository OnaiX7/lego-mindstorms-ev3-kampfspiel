import random
import unittest

from battle import Battle
from config import OUTCOME_PAUSE_MS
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


def play(seed):
    random.seed(seed)
    fighters = create_fighters()
    bodies = [RecordingBody(), RecordingBody()]
    battle = Battle(fighters)
    Game(battle, bodies).play()
    return fighters, bodies, battle


class GameTest(unittest.TestCase):
    def test_games_always_finish_with_exactly_one_winner(self):
        for seed in range(200):
            fighters, bodies, battle = play(seed)
            winner = battle.winner()
            self.assertIsNotNone(winner)
            self.assertFalse(battle.opponent_of(winner).is_alive)
            for fighter, body in zip(fighters, bodies):
                self.assertEqual(body.results, [fighter is winner])

    def test_hp_stays_in_range(self):
        fighters, _, _ = play(seed=1)
        for fighter in fighters:
            self.assertTrue(0 <= fighter.hp <= fighter.max_hp)

    def test_every_action_is_followed_by_a_pause(self):
        pauses = []
        random.seed(2)
        battle = Battle(create_fighters())
        bodies = [RecordingBody(), RecordingBody()]
        Game(battle, bodies, pauses.append).play()
        performed = len(bodies[0].performed) + len(bodies[1].performed)
        self.assertGreater(performed, 0)
        self.assertEqual(pauses, [OUTCOME_PAUSE_MS] * performed)

    def test_full_game_through_protocol_layer(self):
        random.seed(5)
        fighters = create_fighters()
        battle = Battle(fighters)
        Game(battle, build_bodies(fighters, human=False, verbose=False)).play()
        self.assertIsNotNone(battle.winner())

    def test_full_game_against_computer(self):
        random.seed(6)
        fighters = create_fighters()
        battle = Battle(fighters)
        Game(battle, build_bodies(fighters, human=False, verbose=False, solo=True)).play()
        self.assertIsNotNone(battle.winner())


if __name__ == "__main__":
    unittest.main()
