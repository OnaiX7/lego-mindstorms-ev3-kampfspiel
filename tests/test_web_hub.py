import threading
import time
import unittest

from battle import Battle
from roster import create_fighters
from tests.helpers import ScriptedRng
from web.bodies import HumanController
from web.hub import MatchAborted, MatchHub, NoPendingPrompt


def make_hub(controls=("human", "human")):
    fighters = create_fighters(["pikachu", "glurak"])
    battle = Battle(fighters, ScriptedRng(*([0] * 50)))
    setup = {
        "mode": "virtual",
        "players": [
            {"character": "pikachu", "control": controls[0]},
            {"character": "glurak", "control": controls[1]},
        ],
    }
    return battle, MatchHub(battle, setup, speed=0)


class Asker:
    """Führt eine blockierende Auswahl in einem Thread aus."""

    def __init__(self, function, *args):
        self.result = None
        self.error = None
        self.thread = threading.Thread(target=self._run, args=(function, args), daemon=True)
        self.thread.start()

    def _run(self, function, args):
        try:
            self.result = function(*args)
        except Exception as error:
            self.error = error

    def join(self):
        self.thread.join(3)
        assert not self.thread.is_alive(), "Auswahl blockiert noch"


def wait_for_prompt(hub, kind):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        prompt = hub.snapshot()["prompt"]
        if prompt is not None and prompt["kind"] == kind:
            return prompt
        time.sleep(0.005)
    raise AssertionError("keine Auswahl " + kind)


class HumanControllerTest(unittest.TestCase):
    def setUp(self):
        self.battle, self.hub = make_hub()
        self.controller = HumanController(self.hub, self.battle, 0)
        self.allowed = sorted(self.battle.reachable_fields(self.battle.fighters[0]))

    def ask_destination(self):
        return Asker(self.controller.choose_destination, (1, 1), (1, 4), self.allowed)

    def test_destination_prompt_lists_fields_with_usable_moves(self):
        asker = self.ask_destination()
        prompt = wait_for_prompt(self.hub, "destination")
        self.assertEqual((prompt["slot"], prompt["own"], prompt["enemy"], prompt["movePoints"]), (0, [1, 1], [1, 4], 2))
        fields = {tuple(entry["field"]): entry["moves"] for entry in prompt["fields"]}
        self.assertEqual(set(fields), set(self.allowed))
        self.assertIn((1, 1), fields)             # stehen bleiben ist erlaubt
        self.assertEqual(fields[(1, 1)], ["laser", "repair"])  # Gegner 3 Felder entfernt: nur Laser reicht
        self.assertEqual(fields[(1, 3)], ["ram", "laser", "siren", "repair"])  # direkt vor dem Gegner
        self.hub.answer("destination", 0, [1, 1])
        asker.join()

    def test_valid_answer_unblocks_and_returns_a_tuple(self):
        asker = self.ask_destination()
        wait_for_prompt(self.hub, "destination")
        self.hub.answer("destination", 0, [1, 2])
        asker.join()
        self.assertEqual(asker.result, (1, 2))
        self.assertIsNone(self.hub.snapshot()["prompt"])

    def test_invalid_answers_are_rejected_and_the_prompt_stays(self):
        asker = self.ask_destination()
        wait_for_prompt(self.hub, "destination")
        for bad in ([3, 5], [1], "B2", None, [1.5, 2], [True, 1]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.hub.answer("destination", 0, bad)
        self.assertIsNotNone(self.hub.snapshot()["prompt"])
        self.hub.answer("destination", 0, [1, 1])
        asker.join()

    def test_answer_for_wrong_slot_or_kind_is_refused(self):
        asker = self.ask_destination()
        wait_for_prompt(self.hub, "destination")
        with self.assertRaises(NoPendingPrompt):
            self.hub.answer("destination", 1, [1, 1])
        with self.assertRaises(NoPendingPrompt):
            self.hub.answer("move", 0, 0)
        self.hub.answer("destination", 0, [1, 1])
        with self.assertRaises(NoPendingPrompt):  # zweiter Klick auf dieselbe Frage
            self.hub.answer("destination", 0, [1, 1])
        asker.join()

    def test_move_prompt_describes_moves_with_zone_and_cost(self):
        fighter = self.battle.fighters[0]
        fighter.position = (1, 3)  # Pikachu steht direkt vor Glurak (1, 4)
        asker = Asker(self.controller.choose_move, ["Rammen", "Laser", "Sirene", "Reparatur", "Warten"])
        prompt = wait_for_prompt(self.hub, "move")
        ids = [entry["id"] for entry in prompt["moves"]]
        self.assertEqual(ids, ["ram", "laser", "siren", "repair"])
        ram = prompt["moves"][0]
        self.assertEqual(ram["cost"], 100)  # 10 * 100 // Tempo 10
        self.assertEqual(sorted(ram["fields"]), [[0, 3], [1, 2], [1, 4], [2, 3]])
        self.assertEqual(prompt["wait"], {"index": 4, "cost": 60})
        self.assertEqual(prompt["moves"][3]["fields"], [[1, 3]])  # Heilung: nur man selbst
        for bad in (-1, 5, "0", None, True):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.hub.answer("move", 0, bad)
        self.hub.answer("move", 0, 4)
        asker.join()
        self.assertEqual(asker.result, 4)

    def test_abort_releases_a_waiting_player(self):
        asker = self.ask_destination()
        wait_for_prompt(self.hub, "destination")
        self.hub.abort()
        asker.join()
        self.assertIsInstance(asker.error, MatchAborted)

    def test_sleep_notices_abort(self):
        self.hub.abort()
        with self.assertRaises(MatchAborted):
            self.hub.sleep(10)


class SnapshotTest(unittest.TestCase):
    def test_initial_snapshot(self):
        battle, hub = make_hub(("human", "computer"))
        snapshot = hub.snapshot()
        self.assertEqual(snapshot["phase"], "playing")
        self.assertEqual([player["name"] for player in snapshot["players"]], ["Pikachu", "Glurak"])
        self.assertEqual([player["control"] for player in snapshot["players"]], ["human", "computer"])
        self.assertEqual([player["position"] for player in snapshot["players"]], [[1, 1], [1, 4]])

    def test_events_after_a_given_id_only(self):
        battle, hub = make_hub()
        pikachu, glurak = battle.fighters
        hub.turn_started(pikachu)
        hub.turn_started(glurak)
        first = hub.snapshot()["events"]
        self.assertEqual([event["slot"] for event in first], [0, 1])
        later = hub.snapshot(first[0]["id"])["events"]
        self.assertEqual([event["slot"] for event in later], [1])

    def test_hit_with_wall_damage_is_logged_and_emitted(self):
        from moves import get_move

        battle, hub = make_hub()
        pikachu, glurak = battle.fighters
        glurak.position = (1, 5)             # Rückstoß von Pikachu (1,4) trifft die Wand
        pikachu.position = (1, 4)
        hub.move_used(pikachu, get_move("ram"))
        result = battle.resolve(pikachu, get_move("ram"))
        hub.move_resolved(result)
        snapshot = hub.snapshot()
        hit = [event for event in snapshot["events"] if event["type"] == "hit"][0]
        self.assertEqual((hit["slot"], hit["attacker"], hit["wall"]), (1, 0, 8))
        self.assertEqual(snapshot["players"][1]["hp"], glurak.hp)
        self.assertTrue(any("Wand" in entry["text"] for entry in snapshot["log"]))

    def test_banner_returns_to_turn_after_walking(self):
        battle, hub = make_hub()
        pikachu = battle.fighters[0]
        hub.turn_started(pikachu)
        hub.fighter_moved(pikachu, (1, 2))
        self.assertEqual(hub.snapshot()["banner"], "Pikachu läuft")
        hub.set_moving(0, True)
        self.assertTrue(hub.snapshot()["players"][0]["moving"])
        hub.set_moving(0, False)
        self.assertEqual(hub.snapshot()["banner"], "Pikachu ist dran")

    def test_fail_marks_the_match_as_broken(self):
        battle, hub = make_hub()
        hub.fail("Roboter unten antwortet nicht.")
        snapshot = hub.snapshot()
        self.assertEqual((snapshot["phase"], snapshot["error"]), ("error", "Roboter unten antwortet nicht."))
        self.assertIsNone(snapshot["prompt"])

    def test_wait_for_change_returns_early_on_news(self):
        battle, hub = make_hub()
        version = hub.snapshot()["version"]
        threading.Timer(0.05, hub.turn_started, args=(battle.fighters[0],)).start()
        started = time.monotonic()
        self.assertNotEqual(hub.wait_for_change(version, 3), version)
        self.assertLess(time.monotonic() - started, 1)

    def test_wait_for_change_times_out_quietly(self):
        battle, hub = make_hub()
        version = hub.snapshot()["version"]
        self.assertEqual(hub.wait_for_change(version, 0.05), version)


if __name__ == "__main__":
    unittest.main()
