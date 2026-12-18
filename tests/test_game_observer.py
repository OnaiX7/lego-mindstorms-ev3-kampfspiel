import unittest

from battle import Battle
from game import Game
from game_observer import GameObserver
from roster import create_fighters
from tests.helpers import ScriptedBody, ScriptedRng


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def game_started(self):
        self.events.append(("started",))

    def turn_started(self, fighter):
        self.events.append(("turn", fighter.name))

    def fighter_moved(self, fighter, destination):
        self.events.append(("moved", fighter.name, destination, fighter.position))

    def move_used(self, fighter, move):
        self.events.append(("used", fighter.name, move.id))

    def move_resolved(self, result):
        self.events.append(("resolved", result.target.name, result.amount, result.target.hp))

    def turn_ended(self, fighter, move):
        self.events.append(("ended", fighter.name, None if move is None else move.id, fighter.time))

    def game_finished(self, winner):
        self.events.append(("finished", winner.name))


class GameObserverTest(unittest.TestCase):
    def play(self, rex_body, volt_body, rex_hp=None):
        fighters = create_fighters()
        if rex_hp is not None:
            fighters[0].hp = rex_hp
        battle = Battle(fighters, ScriptedRng(*([0] * 20)))
        recorder = Recorder()
        Game(battle, [rex_body, volt_body], observer=recorder).play()
        return recorder.events

    def test_events_come_in_game_order(self):
        events = self.play(ScriptedBody(), ScriptedBody(destinations=[(1, 4)], moves=[0]), rex_hp=18)
        self.assertEqual(events, [
            ("started",),
            ("turn", "Volt"),
            ("used", "Volt", "laser"),
            ("resolved", "Rex", 18, 0),
            ("ended", "Volt", "laser", 91),
            ("finished", "Volt"),
        ])

    def test_walking_is_reported_with_the_new_position(self):
        # Volt läuft nach (1,3) und wartet, Rex bleibt und wartet, dann besiegt Volt Rex.
        volt = ScriptedBody(destinations=[(1, 3), (1, 3)], moves=[1, 0])
        rex = ScriptedBody(destinations=[(1, 1)], moves=[0])
        events = self.play(rex, volt, rex_hp=18)
        self.assertIn(("moved", "Volt", (1, 3), (1, 3)), events)
        self.assertEqual(events[-1], ("finished", "Volt"))

    def test_game_works_without_observer(self):
        fighters = create_fighters()
        fighters[0].hp = 18
        battle = Battle(fighters, ScriptedRng(*([0] * 20)))
        Game(battle, [ScriptedBody(), ScriptedBody(destinations=[(1, 4)], moves=[0])]).play()
        self.assertIsNotNone(battle.winner())


if __name__ == "__main__":
    unittest.main()
