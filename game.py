"""Der Spielablauf: fragt die Spieler, wendet die Regeln an, steuert die Displays."""

import messages
from battle import PlannedAction


class Game:
    def __init__(self, battle, bodies):
        """`bodies[i]` ist der Körper des Kämpfers mit `slot == i`."""
        self._battle = battle
        self._fighters = battle.fighters
        self._bodies = bodies
        self._round = 0

    def play(self):
        self._show_same_status("Kampf beginnt!")
        while self._battle.winner() is None:
            self._play_round()
        self._announce_winner()

    def _play_round(self):
        self._round += 1
        self._show_same_status("Runde {}".format(self._round))
        actions = [self._ask_for_action(fighter) for fighter in self._fighters]
        for action in self._battle.order_by_speed(actions):
            if self._battle.winner() is not None:
                break  # Der Gegner ist schon besiegt, die zweite Aktion entfällt
            self._execute(action)

    def _ask_for_action(self, fighter):
        move_names = [move.name for move in fighter.moves]
        move = fighter.moves[self._bodies[fighter.slot].choose_move(move_names)]
        return PlannedAction(fighter, move)

    def _execute(self, action):
        self._show_status(lambda viewer: messages.announcement(action, viewer))
        self._bodies[action.fighter.slot].perform(action.move.id)
        result = self._battle.resolve(action)
        self._show_same_status(messages.outcome(result))

    def _show_same_status(self, text):
        self._show_status(lambda viewer: text)

    def _show_status(self, text_for_viewer):
        for fighter in self._fighters:
            self._bodies[fighter.slot].show_status(
                fighter.name, fighter.hp, fighter.max_hp, text_for_viewer(fighter)
            )

    def _announce_winner(self):
        winner = self._battle.winner()
        for fighter in self._fighters:
            self._bodies[fighter.slot].show_result(fighter is winner)
