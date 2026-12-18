"""Der Spielablauf: Zug für Zug nach der Zeitleiste, mit Laufen und Fähigkeiten."""

import messages
from config import OUTCOME_PAUSE_MS
from game_observer import GameObserver
from status_view import StatusView


def _no_pause(milliseconds):
    pass


class Game:
    def __init__(self, battle, bodies, pause=_no_pause, observer=None):
        """`bodies[i]` ist der Körper des Kämpfers mit `slot == i`.

        `pause(ms)` gibt den Spielern Zeit, das Ergebnis zu lesen (auf dem EV3: `wait`).
        `observer` (ein GameObserver) wird über den Ablauf informiert, z. B. für die Webseite.
        """
        self._battle = battle
        self._fighters = battle.fighters
        self._bodies = bodies
        self._pause = pause
        self._observer = observer if observer is not None else GameObserver()

    def play(self):
        self._observer.game_started()
        self._show_same_status("Kampf beginnt!")
        while self._battle.winner() is None:
            self._play_turn(self._battle.next_fighter())
        self._announce_winner()

    def _play_turn(self, fighter):
        self._observer.turn_started(fighter)
        self._show_status(lambda viewer: messages.turn_banner(fighter, viewer))
        self._move_phase(fighter)
        move = self._choose_move(fighter)
        if move is not None:
            self._use_move(fighter, move)
        self._battle.end_turn(fighter, move)
        self._observer.turn_ended(fighter, move)

    # --- Laufen -----------------------------------------------------------

    def _move_phase(self, fighter):
        body = self._bodies[fighter.slot]
        paths = self._battle.reachable_fields(fighter)
        opponent = self._battle.opponent_of(fighter)
        destination = body.choose_destination(fighter.position, opponent.position, sorted(paths))
        if destination == fighter.position or destination not in paths:
            return
        legs = self._battle.move(fighter, paths[destination])
        self._observer.fighter_moved(fighter, destination)
        self._show_status(lambda viewer: messages.movement(fighter, viewer))
        body.walk(legs)
        self._show_status(lambda viewer: messages.turn_banner(fighter, viewer))

    # --- Fähigkeiten ------------------------------------------------------

    def _choose_move(self, fighter):
        """Die gewählte Fähigkeit, oder None für "Warten"."""
        usable = self._battle.usable_moves(fighter)
        names = [move.name for move in usable] + [messages.WAIT_LABEL]
        index = self._bodies[fighter.slot].choose_move(names)
        return usable[index] if index < len(usable) else None

    def _use_move(self, fighter, move):
        body = self._bodies[fighter.slot]
        if not move.is_heal:
            angle = self._battle.face_opponent(fighter)
            if angle:
                body.turn(angle)
        self._observer.move_used(fighter, move)
        self._show_status(lambda viewer: messages.announcement(fighter, move, viewer))
        body.perform(move.id)
        result = self._battle.resolve(fighter, move)
        self._observer.move_resolved(result)
        if result.push_legs:
            self._bodies[result.target.slot].walk(result.push_legs)
        self._show_same_status(messages.outcome(result))
        self._pause(OUTCOME_PAUSE_MS)

    # --- Anzeige ----------------------------------------------------------

    def _show_same_status(self, text):
        self._show_status(lambda viewer: text)

    def _show_status(self, text_for_viewer):
        for fighter in self._fighters:
            opponent = self._battle.opponent_of(fighter)
            view = StatusView(
                fighter.name,
                fighter.hp,
                fighter.max_hp,
                fighter.position,
                opponent.position,
                text_for_viewer(fighter),
            )
            self._bodies[fighter.slot].show_status(view)

    def _announce_winner(self):
        winner = self._battle.winner()
        self._observer.game_finished(winner)
        for fighter in self._fighters:
            self._bodies[fighter.slot].show_result(fighter is winner)
