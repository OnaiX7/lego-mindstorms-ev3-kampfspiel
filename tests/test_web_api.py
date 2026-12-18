"""Die HTTP-Schnittstelle der Webseite (braucht Flask; ohne Flask werden die Tests übersprungen)."""

import threading
import time
import unittest

try:
    import flask  # noqa: F401
except ImportError:
    flask = None

from protocol import PlayerTimeout

if flask is not None:
    from web.match import MatchManager
    from web.server import create_app

COMPUTERS = {"mode": "virtual", "players": [
    {"character": "pikachu", "control": "computer"},
    {"character": "glurak", "control": "computer"},
]}
HUMAN_VS_COMPUTER = {"mode": "virtual", "players": [
    {"character": "pikachu", "control": "human"},
    {"character": "glurak", "control": "computer"},
]}


class BrokenLink:
    """Ein Roboter, der nicht antwortet."""

    def __init__(self, slot):
        self.slot = slot

    def connect(self):
        pass

    def call(self, command, args, timeout_ms):
        raise PlayerTimeout("Roboter {} antwortet nicht".format("oben" if self.slot == 0 else "unten"))

    def send_end(self):
        pass

    def disconnect(self):
        pass


def wait_for(client, condition, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = client.get("/api/state").get_json()
        if condition(state):
            return state
        time.sleep(0.01)
    raise AssertionError("Zustand wurde nicht erreicht: {}".format(state.get("phase")))


@unittest.skipIf(flask is None, "Flask ist nicht installiert")
class ApiTest(unittest.TestCase):
    def setUp(self):
        self.manager = MatchManager(BrokenLink, speed=0)
        self.client = create_app(self.manager).test_client()

    def tearDown(self):
        self.manager.stop()

    def test_index_and_assets_are_served(self):
        for path, kind in (("/", "text/html"), ("/static/app.js", "javascript"), ("/static/style.css", "text/css"),
                           ("/static/fonts/bricolage-grotesque.woff2", "font")):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn(kind, response.content_type, path)
            response.close()

    def test_setup_describes_board_moves_and_characters(self):
        info = self.client.get("/api/setup").get_json()
        self.assertEqual(info["board"], {"columns": 4, "rows": 6, "midline": 3, "starts": [[1, 1], [1, 4]], "wallDamage": 8})
        self.assertEqual(set(info["moves"]), {"ram", "whirl", "siren", "laser", "repair"})
        self.assertEqual(info["moves"]["ram"]["pattern"], "melee")
        self.assertEqual(len(info["characters"]), 15)
        pikachu = [c for c in info["characters"] if c["id"] == "pikachu"][0]
        self.assertEqual((pikachu["dex"], pikachu["name"]), (25, "Pikachu"))
        self.assertEqual(sorted(pikachu["moves"]), ["laser", "ram", "repair", "siren"])

    def test_state_without_match_is_idle(self):
        self.assertEqual(self.client.get("/api/state").get_json()["phase"], "idle")

    def test_invalid_setup_is_a_400_with_message(self):
        response = self.client.post("/api/match", json={"mode": "virtual", "players": []})
        self.assertEqual(response.status_code, 400)
        self.assertIn("zwei Spieler", response.get_json()["error"])
        self.assertEqual(self.client.post("/api/match", data="kein json").status_code, 400)

    def test_computer_match_runs_to_the_end(self):
        self.assertEqual(self.client.post("/api/match", json=COMPUTERS).get_json(), {"ok": True, "matchId": 1})
        state = wait_for(self.client, lambda s: s["phase"] == "finished")
        self.assertEqual(state["matchId"], 1)
        self.assertIn(state["winner"], (0, 1))
        self.assertTrue(any("gewinnt" in entry["text"] for entry in state["log"]))

    def test_human_turn_through_the_api(self):
        self.client.post("/api/match", json=HUMAN_VS_COMPUTER)
        state = wait_for(self.client, lambda s: s.get("prompt") and s["prompt"]["kind"] == "destination")
        prompt = state["prompt"]
        self.assertEqual(prompt["slot"], 0)

        wrong_slot = self.client.post("/api/destination", json={"slot": 1, "field": [1, 1]})
        self.assertEqual(wrong_slot.status_code, 409)
        unreachable = self.client.post("/api/destination", json={"slot": 0, "field": [3, 5]})
        self.assertEqual(unreachable.status_code, 400)
        self.assertIn("nicht erreichbar", unreachable.get_json()["error"])
        too_early = self.client.post("/api/move", json={"slot": 0, "index": 0})
        self.assertEqual(too_early.status_code, 409)

        target = [entry["field"] for entry in prompt["fields"] if entry["field"] != prompt["own"]][0]
        self.assertEqual(self.client.post("/api/destination", json={"slot": 0, "field": target}).status_code, 200)
        state = wait_for(self.client, lambda s: s.get("prompt") and s["prompt"]["kind"] == "move")
        self.assertEqual(state["players"][0]["position"], target)
        self.assertEqual(self.client.post("/api/move", json={"slot": 0, "index": 999}).status_code, 400)
        waiting = state["prompt"]["wait"]["index"]
        self.assertEqual(self.client.post("/api/move", json={"slot": 0, "index": waiting}).status_code, 200)
        wait_for(self.client, lambda s: s["players"][0]["time"] > 0)

    def test_answers_without_a_match_are_refused(self):
        self.assertEqual(self.client.post("/api/move", json={"slot": 0, "index": 0}).status_code, 409)
        self.assertEqual(self.client.post("/api/destination", json={"slot": 7, "field": [0, 0]}).status_code, 409)

    def test_long_poll_wakes_up_on_news(self):
        self.client.post("/api/match", json=HUMAN_VS_COMPUTER)
        state = wait_for(self.client, lambda s: s.get("prompt") is not None)
        query = "/api/state?matchId={}&version={}&since={}".format(state["matchId"], state["version"], state["lastEvent"])
        threading.Timer(0.1, lambda: self.client.post(
            "/api/destination", json={"slot": 0, "field": [1, 1]})).start()
        started = time.monotonic()
        news = self.client.get(query).get_json()
        self.assertGreater(news["version"], state["version"])
        self.assertLess(time.monotonic() - started, 5)

    def test_new_match_resets_events_for_clients(self):
        self.client.post("/api/match", json=COMPUTERS)
        wait_for(self.client, lambda s: s["phase"] == "finished")
        self.client.post("/api/match", json=COMPUTERS)
        state = self.client.get("/api/state?matchId=1&version=999&since=9999").get_json()
        self.assertEqual(state["matchId"], 2)
        self.assertGreaterEqual(state["lastEvent"], 0)

    def test_live_match_with_silent_robots_is_a_503(self):
        response = self.client.post("/api/match", json=dict(COMPUTERS, mode="live"))
        self.assertEqual(response.status_code, 503)
        self.assertIn("antwortet nicht", response.get_json()["error"])
        self.assertEqual(self.client.get("/api/state").get_json()["phase"], "idle")

    def test_robot_check(self):
        robots = self.client.get("/api/robots").get_json()["robots"]
        self.assertEqual([robot["online"] for robot in robots], [False, False])
        self.assertEqual([robot["name"] for robot in robots], ["oben", "unten"])

    def test_stop_ends_the_match(self):
        self.client.post("/api/match", json=HUMAN_VS_COMPUTER)
        wait_for(self.client, lambda s: s.get("prompt") is not None)
        self.assertEqual(self.client.post("/api/match/stop").status_code, 200)
        self.assertFalse(self.manager.match.running)


if __name__ == "__main__":
    unittest.main()
