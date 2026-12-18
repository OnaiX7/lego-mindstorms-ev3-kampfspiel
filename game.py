"""Der Spielablauf: fragt die Spieler, wendet die Regeln an, steuert die Displays."""

import messages
from battle import PlannedAction
from moves import MoveKind


class Game:
    def __init__(self, fighters, bodies, battle):
        """`bodies[i]` ist der Körper des Kämpfers mit `slot == i`."""
        self._fighters = fighters
        self._bodies = bodies
        self._battle = battle
        self._round = 0

    def play(self):
        self._show_same_status("Kampf beginnt!")
        while self._battle.winning_team() is None:
            self._play_round()
        self._announce_winner()

    # --- Runde ------------------------------------------------------------

    def _play_round(self):
        self._round += 1
        self._show_same_status("Runde {}".format(self._round))
        actions = self._collect_actions()
        for action in self._battle.order_by_speed(actions):
            if self._battle.winning_team() is not None:
                break
            if action.fighter.is_alive:
                self._execute(action)

    def _collect_actions(self):
        return [self._ask_for_action(fighter) for fighter in self._battle.living_fighters()]

    def _ask_for_action(self, fighter):
        body = self._bodies[fighter.slot]
        move = fighter.moves[body.choose_move([move.name for move in fighter.moves])]
        return PlannedAction(fighter, move, self._ask_for_target(fighter, move, body))

    def _ask_for_target(self, fighter, move, body):
        if move.kind == MoveKind.HEAL:
            return fighter
        enemies = self._battle.living_enemies_of(fighter)
        if len(enemies) == 1:
            return enemies[0]
        return enemies[body.choose_target([enemy.name for enemy in enemies])]

    def _execute(self, action):
        self._show_status(lambda viewer: messages.announcement(action, viewer))
        self._bodies[action.fighter.slot].perform(action.move.id)
        result = self._battle.resolve(action)
        self._show_same_status(messages.outcome(result))

    # --- Anzeige ----------------------------------------------------------

    def _show_same_status(self, text):
        self._show_status(lambda viewer: text)

    def _show_status(self, text_for_viewer):
        for fighter in self._fighters:
            self._bodies[fighter.slot].show_status(
                fighter.name, fighter.hp, fighter.max_hp, text_for_viewer(fighter)
            )

    def _announce_winner(self):
        winner = self._battle.winning_team()
        for fighter in self._fighters:
            self._bodies[fighter.slot].show_result(fighter.team == winner)
