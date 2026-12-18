import unittest
import zlib

from battle import Battle
from computer_player import ComputerBody
from game import Game
from roster import POKEMON_IDS, create_fighter, create_fighters, start_field
from board import NORTH, SOUTH


class SeededRng:
    def __init__(self, seed):
        import random
        self._random = random.Random(seed)

    def randint(self, low, high):
        return self._random.randint(low, high)


def play(first_id, second_id, seed):
    rng = SeededRng(seed)
    fighters = create_fighters([first_id, second_id])
    battle = Battle(fighters, rng)
    bodies = [ComputerBody(fighter, battle, lambda ms: None, rng) for fighter in fighters]
    Game(battle, bodies).play()
    return battle.winner().slot


class RosterTest(unittest.TestCase):
    def test_default_fighters_are_rex_and_volt(self):
        self.assertEqual([fighter.name for fighter in create_fighters()], ["Rex", "Volt"])

    def test_start_fields_belong_to_the_slot_not_the_character(self):
        for character_id in POKEMON_IDS:
            upper = create_fighter(0, character_id)
            lower = create_fighter(1, character_id)
            self.assertEqual((upper.position, upper.heading), (start_field(0), SOUTH))
            self.assertEqual((lower.position, lower.heading), (start_field(1), NORTH))

    def test_every_pokemon_is_playable_on_the_display(self):
        self.assertEqual(len(POKEMON_IDS), 15)
        for character_id in POKEMON_IDS:
            fighter = create_fighter(0, character_id)
            self.assertTrue(fighter.name.isascii(), fighter.name)  # EV3-Schrift kennt keine Umlaute
            self.assertLessEqual(len(fighter.name), 10)
            self.assertEqual(len(fighter.moves), 4)
            self.assertIn("repair", [move.id for move in fighter.moves])
            self.assertGreater(fighter.max_hp, 0)
            self.assertGreaterEqual(fighter.move_points, 1)

    def test_pokemon_are_balanced_against_each_other(self):
        """Jedes Pokémon gewinnt grob die Hälfte seiner Kämpfe (Computer gegen Computer)."""
        wins = {character_id: 0 for character_id in POKEMON_IDS}
        games = {character_id: 0 for character_id in POKEMON_IDS}
        for first in POKEMON_IDS:
            for second in POKEMON_IDS:
                if first == second:
                    continue
                for repeat in range(2):
                    winner = play(first, second, zlib.crc32("{}{}{}".format(first, second, repeat).encode()))
                    wins[first if winner == 0 else second] += 1
                    games[first] += 1
                    games[second] += 1
        for character_id in POKEMON_IDS:
            rate = wins[character_id] / games[character_id]
            self.assertTrue(0.25 <= rate <= 0.75, "{}: {:.0%}".format(character_id, rate))

    def test_both_sides_of_the_field_are_fair(self):
        upper_wins = total = 0
        for first in POKEMON_IDS[:7]:
            for second in POKEMON_IDS[7:]:
                for repeat in range(2):
                    total += 1
                    upper_wins += play(first, second, zlib.crc32("{}{}{}".format(second, first, repeat).encode())) == 0
        self.assertTrue(0.3 <= upper_wins / total <= 0.7, upper_wins / total)


if __name__ == "__main__":
    unittest.main()
