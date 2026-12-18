"""Der Anzeigezustand eines Kampfes für die Webseite.

Der Hub hört dem Spiel als `GameObserver` zu und baut daraus, was der Browser
sieht: Spielstand, Meldungen, Ereignisse für Animationen. Außerdem lässt er die
Spielschleife auf Klicks des Spielers warten (`ask` / `answer`).

Alles hier läuft nebenläufig: Das Spiel in einem eigenen Thread, die
HTTP-Anfragen in anderen. Jeder Zugriff auf den Zustand hält deshalb `_cond`.
"""

import threading

from game_observer import GameObserver
from web.patterns import affected_fields, field_name

_EVENT_LIMIT = 300
_LOG_LIMIT = 80
_NOTHING = object()


class MatchAborted(Exception):
    """Der Kampf wurde von außen abgebrochen (neuer Kampf oder Stopp)."""


class NoPendingPrompt(Exception):
    """Es wird gerade keine passende Eingabe erwartet."""


class MatchHub(GameObserver):
    def __init__(self, battle, setup, speed=1.0):
        """`setup` ist die geprüfte Konfiguration (siehe web/match.py), `speed` skaliert die Pausen."""
        self._battle = battle
        self._speed = speed
        self._mode = setup["mode"]
        self._cond = threading.Condition()
        self._aborted = threading.Event()
        self._version = 1
        self._phase = "playing"
        self._active = None
        self._banner = "Der Kampf beginnt!"
        self._prompt = None
        self._validate = None
        self._answer = _NOTHING
        self._events = []
        self._next_id = 1
        self._log = []
        self._winner = None
        self._error = None
        self._players = [
            self._new_player(fighter, setup["players"][fighter.slot]) for fighter in battle.fighters
        ]

    # --- Zugriff von der Spielschleife -------------------------------------

    def sleep(self, milliseconds):
        """Pause, die ein Abbrechen sofort bemerkt."""
        if self._aborted.wait(milliseconds / 1000.0 * self._speed):
            raise MatchAborted()

    def ask(self, prompt, validate):
        """Zeigt dem Spieler eine Auswahl und blockiert, bis er sie getroffen hat."""
        with self._cond:
            self._prompt = prompt
            self._validate = validate
            self._answer = _NOTHING
            self._touch()
            while self._answer is _NOTHING:
                if self._aborted.is_set():
                    raise MatchAborted()
                self._cond.wait(0.5)
            return self._answer

    def set_moving(self, slot, moving):
        with self._cond:
            self._players[slot]["moving"] = moving
            if not moving and slot == self._active and self._phase == "playing":
                self._banner = self._turn_banner(self._battle.fighters[slot])
            self._touch()

    def fail(self, message):
        with self._cond:
            self._phase = "error"
            self._error = message
            self._prompt = None
            self._banner = message
            self._add_log(message, "warn")
            self._touch()

    # --- Zugriff von den HTTP-Anfragen -------------------------------------

    def answer(self, kind, slot, value):
        """Nimmt die Antwort des Spielers entgegen. ValueError bei ungültigem Wert."""
        with self._cond:
            prompt = self._prompt
            if prompt is None or prompt["kind"] != kind or prompt["slot"] != slot:
                raise NoPendingPrompt("Gerade wird keine solche Eingabe erwartet.")
            checked = self._validate(value)
            self._prompt = None
            self._answer = checked
            self._touch()

    def abort(self):
        with self._cond:
            self._aborted.set()
            self._cond.notify_all()

    def snapshot(self, since_event=0):
        with self._cond:
            return self._snapshot(since_event)

    def wait_for_change(self, version, timeout):
        """Wartet höchstens `timeout` Sekunden auf eine neuere Version und liefert dann den Stand."""
        with self._cond:
            if self._version == version:
                self._cond.wait(timeout)
            return self._version

    # --- GameObserver -------------------------------------------------------

    def game_started(self):
        with self._cond:
            first, second = self._battle.fighters
            self._add_log("{} gegen {} – der Kampf beginnt!".format(first.name, second.name), "info")
            self._touch()

    def turn_started(self, fighter):
        with self._cond:
            self._active = fighter.slot
            self._banner = self._turn_banner(fighter)
            self._emit("turn", slot=fighter.slot)
            self._touch()

    def fighter_moved(self, fighter, destination):
        with self._cond:
            start = self._players[fighter.slot]["position"]
            self._sync_position(fighter)
            self._banner = "{} läuft".format(fighter.name)
            self._add_log("{} läuft von {} nach {}.".format(
                fighter.name, field_name(start), field_name(destination)), "walk")
            self._emit("walk", slot=fighter.slot, origin=start, destination=list(destination))
            self._touch()

    def move_used(self, fighter, move):
        with self._cond:
            for other in self._battle.fighters:
                self._players[other.slot]["heading"] = other.heading  # der Angreifer hat sich gedreht
            self._banner = "{} setzt {} ein!".format(fighter.name, move.name)
            self._emit(
                "attack",
                slot=fighter.slot,
                move=move.id,
                fields=affected_fields(move, fighter.position),
                target=self._battle.opponent_of(fighter).slot,
            )
            self._touch()

    def move_resolved(self, result):
        with self._cond:
            for fighter in self._battle.fighters:
                self._players[fighter.slot]["hp"] = fighter.hp
                self._sync_position(fighter)
            if result.move.is_heal:
                self._resolve_heal(result)
            else:
                self._resolve_hit(result)
            self._touch()

    def turn_ended(self, fighter, move):
        with self._cond:
            self._players[fighter.slot]["time"] = fighter.time
            self._touch()

    def game_finished(self, winner):
        with self._cond:
            self._phase = "finished"
            self._winner = winner.slot
            self._active = None
            self._banner = "{} gewinnt!".format(winner.name)
            self._add_log("{} gewinnt den Kampf!".format(winner.name), "win")
            self._emit("win", slot=winner.slot)
            self._touch()

    # --- intern (alle mit gehaltenem _cond) ---------------------------------

    def _new_player(self, fighter, config):
        return {
            "slot": fighter.slot,
            "character": config["character"],
            "name": fighter.name,
            "control": config["control"],
            "hasRobot": self._mode == "live",
            "hp": fighter.hp,
            "maxHp": fighter.max_hp,
            "speed": fighter.speed,
            "movePoints": fighter.move_points,
            "position": list(fighter.position),
            "heading": fighter.heading,
            "time": fighter.time,
            "moving": False,
        }

    def _turn_banner(self, fighter):
        thinking = "überlegt" if self._players[fighter.slot]["control"] == "computer" else "ist dran"
        return "{} {}".format(fighter.name, thinking)

    def _sync_position(self, fighter):
        player = self._players[fighter.slot]
        player["position"] = list(fighter.position)
        player["heading"] = fighter.heading

    def _resolve_heal(self, result):
        name = result.fighter.name
        self._banner = "{} +{} HP".format(name, result.amount)
        self._add_log("{} setzt {} ein und heilt {} HP.".format(name, result.move.name, result.amount), "heal")
        self._emit("heal", slot=result.fighter.slot, amount=result.amount)

    def _resolve_hit(self, result):
        attacker, target = result.fighter, result.target
        self._banner = "Treffer! {} −{}".format(target.name, result.amount)
        self._add_log("{} setzt {} ein: {} verliert {} HP.".format(
            attacker.name, result.move.name, target.name, result.amount), "hit")
        if result.wall_damage:
            self._banner += " · Wand −{}".format(result.wall_damage)
            self._add_log("{} knallt an die Wand: −{} HP.".format(target.name, result.wall_damage), "wall")
        self._emit(
            "hit",
            slot=target.slot,
            attacker=attacker.slot,
            move=result.move.id,
            amount=result.amount,
            wall=result.wall_damage,
            pushed=bool(result.push_legs),
        )
        if result.target_defeated:
            self._add_log("{} ist besiegt!".format(target.name), "win")
            self._emit("defeat", slot=target.slot)

    def _emit(self, kind, **data):
        event = {"id": self._next_id, "type": kind}
        event.update(data)
        self._next_id += 1
        self._events.append(event)
        del self._events[:-_EVENT_LIMIT]

    def _add_log(self, text, tone):
        self._log.append({"id": self._next_id, "text": text, "tone": tone})
        self._next_id += 1
        del self._log[:-_LOG_LIMIT]

    def _touch(self):
        self._version += 1
        self._cond.notify_all()

    def _snapshot(self, since_event):
        return {
            "version": self._version,
            "phase": self._phase,
            "mode": self._mode,
            "active": self._active,
            "banner": self._banner,
            "players": [dict(player) for player in self._players],
            "prompt": self._prompt,
            "events": [event for event in self._events if event["id"] > since_event],
            "lastEvent": self._next_id - 1,
            "log": list(self._log),
            "winner": self._winner,
            "error": self._error,
        }
