"""Einen Kampf aufbauen, starten und verwalten (immer höchstens einer gleichzeitig)."""

import threading
import traceback

import config
from battle import Battle
from computer_player import ComputerBody
from game import Game
from protocol import LinkError, PlayerTimeout
from remote_body import RemoteBody
from roster import POKEMON_IDS, create_fighters
from web.bodies import HumanController, MatchBody
from web.hub import MatchHub, MatchAborted
from web.pc_mqtt_link import robot_label

MODES = ("virtual", "live")
CONTROLS = ("human", "computer")


class SetupError(ValueError):
    """Die Einstellungen für den Kampf sind unvollständig oder ungültig."""


def parse_setup(data):
    """Prüft die Einstellungen aus dem Browser und liefert sie in fester Form."""
    if not isinstance(data, dict):
        raise SetupError("Einstellungen fehlen.")
    mode = data.get("mode", "virtual")
    if mode not in MODES:
        raise SetupError("Unbekannter Modus.")
    players = data.get("players")
    if not isinstance(players, list) or len(players) != 2:
        raise SetupError("Es werden genau zwei Spieler gebraucht.")
    parsed = []
    for player in players:
        if not isinstance(player, dict):
            raise SetupError("Spielereinstellung ungültig.")
        character = player.get("character")
        control = player.get("control", "human")
        if character not in POKEMON_IDS:
            raise SetupError("Bitte für beide Spieler ein Pokémon wählen.")
        if control not in CONTROLS:
            raise SetupError("Unbekannte Steuerung.")
        parsed.append({"character": character, "control": control})
    return {"mode": mode, "players": parsed}


class Match:
    """Ein laufender oder beendeter Kampf samt Spiel-Thread."""

    def __init__(self, hub, game, links):
        self.hub = hub
        self._game = game
        self._links = links
        self._thread = threading.Thread(target=self._run, name="kampf", daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self.hub.abort()
        self._thread.join(timeout=10)

    @property
    def running(self):
        return self._thread.is_alive()

    def _run(self):
        try:
            self._game.play()
        except MatchAborted:
            pass
        except LinkError as error:
            text = str(error)
            self.hub.fail("{}{} Das Spiel wurde abgebrochen.".format(text, "" if text.endswith(".") else "."))
        except Exception as error:  # Ein Fehler soll auf der Webseite erscheinen, nicht verschwinden
            traceback.print_exc()
            self.hub.fail("Unerwarteter Fehler: {}".format(error))
        finally:
            for link in self._links:
                link.send_end()
                link.disconnect()


class MatchManager:
    def __init__(self, link_factory, speed=1.0):
        """`link_factory(slot)` liefert die Verbindung zum Roboter des Kämpfers `slot`."""
        self._link_factory = link_factory
        self._speed = speed
        self._lock = threading.Lock()
        self._match = None
        self._match_id = 0

    @property
    def match(self):
        return self._match

    @property
    def match_id(self):
        return self._match_id

    def start(self, data):
        """Startet einen neuen Kampf (ein laufender wird abgebrochen). SetupError / LinkError bei Problemen."""
        setup = parse_setup(data)
        with self._lock:
            self._stop_locked()
            links = self._connect_robots() if setup["mode"] == "live" else []
            match = self._build(setup, links)
            self._match = match
            self._match_id += 1
            match.start()

    def stop(self):
        with self._lock:
            self._stop_locked()

    def check_robots(self):
        """Fragt beide Roboter an. Liefert pro Roboter, ob er antwortet. Nur ohne laufenden Kampf."""
        with self._lock:
            if self._match is not None and self._match.running:
                raise LinkError("Während eines Kampfes kann nicht geprüft werden.")
            results = [None, None]
            threads = [
                threading.Thread(target=self._check_one, args=(slot, results)) for slot in range(2)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            return results

    # --- intern -------------------------------------------------------------

    def _stop_locked(self):
        if self._match is not None:
            self._match.stop()

    def _build(self, setup, links):
        fighters = create_fighters([player["character"] for player in setup["players"]])
        battle = Battle(fighters)
        hub = MatchHub(battle, setup, self._speed)
        bodies = []
        for slot, player in enumerate(setup["players"]):
            if player["control"] == "human":
                controller = HumanController(hub, battle, slot)
            else:
                controller = ComputerBody(fighters[slot], battle, hub.sleep)
            robot = RemoteBody(links[slot]) if links else None
            bodies.append(MatchBody(slot, hub, controller, robot))
        return Match(hub, Game(battle, bodies, hub.sleep, observer=hub), links)

    def _connect_robots(self):
        """Verbindet beide Roboter und prüft per Ping, dass sie antworten."""
        links = [self._link_factory(slot) for slot in range(2)]
        try:
            for link in links:
                link.connect()
            problems = self._ping_all(links)
        except LinkError:
            self._close(links)
            raise
        if problems:
            self._close(links)
            raise LinkError(" ".join(problems))
        return links

    def _ping_all(self, links):
        problems = [None, None]

        def ping(slot):
            try:
                RemoteBody(links[slot]).ping()
            except LinkError as error:
                problems[slot] = "{}. Läuft auf dem EV3 das Programm „{}“?".format(
                    error, _PROGRAM_NAMES[slot])

        threads = [threading.Thread(target=ping, args=(slot,)) for slot in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return [problem for problem in problems if problem]

    def _check_one(self, slot, results):
        name = robot_label(slot)
        link = self._link_factory(slot)
        try:
            link.connect()
            RemoteBody(link).ping()
            results[slot] = {"slot": slot, "name": name, "online": True, "error": None}
        except PlayerTimeout:
            results[slot] = {"slot": slot, "name": name, "online": False, "error": (
                "Keine Antwort. Läuft auf diesem EV3 das Programm und ist im Menü \"{}\" gewählt (nicht nur "
                "gestartet)? Broker, Topic und Slot müssen auf PC und EV3 zusammenpassen "
                "(Topic: {}).".format(_PROGRAM_NAMES[slot], config.MQTT_TOPIC))}
        except LinkError as error:
            results[slot] = {"slot": slot, "name": name, "online": False, "error": str(error)}
        finally:
            link.disconnect()

    @staticmethod
    def _close(links):
        for link in links:
            link.disconnect()


_PROGRAM_NAMES = ("Web oben", "Web unten")
