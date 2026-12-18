"""Körper für den PC: Ausgabe auf der Konsole, Auswahl per Tastatur oder Zufall."""

import randomness
from config import BOARD_COLUMNS, BOARD_ROWS
from fighter_body import FighterBody


def render_board(own, enemy, allowed=()):
    """Das Spielfeld als Text. O = du, X = Gegner, + = erlaubtes Zielfeld, = = Mittellinie."""
    lines = ["    " + " ".join(str(column + 1) for column in range(BOARD_COLUMNS))]
    for row in range(BOARD_ROWS):
        if row == BOARD_ROWS // 2:
            lines.append("   " + "=" * (2 * BOARD_COLUMNS + 1))
        cells = [_cell_symbol((column, row), own, enemy, allowed) for column in range(BOARD_COLUMNS)]
        lines.append("{:>2}  {}".format(row + 1, " ".join(cells)))
    return "\n".join(lines)


def _cell_symbol(field, own, enemy, allowed):
    if field == own:
        return "O"
    if field == enemy:
        return "X"
    return "+" if field in allowed else "."


class ConsoleBody(FighterBody):
    def __init__(self, label, human=False, verbose=True, rng=randomness):
        self._label = label
        self._human = human
        self._verbose = verbose
        self._rng = rng

    def show_status(self, view):
        text = view.text.replace("\n", " ")
        self._say("HP {:>3}/{:<3} Feld {} | {}".format(
            view.hp, view.max_hp, _readable(view.position), text))

    def choose_destination(self, own, enemy, allowed):
        if not self._human:
            return allowed[self._rng.randint(0, len(allowed) - 1)]
        print(render_board(own, enemy, allowed))
        while True:
            answer = input("[{}] Zielfeld (Spalte Zeile), Enter = stehen bleiben: ".format(self._label))
            if not answer.strip():
                return own
            parts = answer.split()
            if len(parts) == 2 and all(part.isdigit() for part in parts):
                field = (int(parts[0]) - 1, int(parts[1]) - 1)
                if field in allowed:
                    return field

    def choose_move(self, move_names):
        if not self._human:
            return self._rng.randint(0, len(move_names) - 1)
        print("[{}] Aktion waehlen:".format(self._label))
        for number, name in enumerate(move_names, 1):
            print("  {}) {}".format(number, name))
        while True:
            answer = input("> ")
            if answer.isdigit() and 1 <= int(answer) <= len(move_names):
                return int(answer) - 1

    def walk(self, legs):
        self._say("   *** laeuft {} Feld(er) ***".format(len(legs)))

    def turn(self, degrees):
        self._say("   *** dreht sich um {} Grad ***".format(degrees))

    def perform(self, move_id):
        self._say("   *** fuehrt '{}' aus (Bewegung + Sound) ***".format(move_id))

    def show_result(self, has_won):
        self._say("GEWONNEN!" if has_won else "VERLOREN...")

    def _say(self, text):
        if self._verbose:
            print("[{:<5}] {}".format(self._label, text))


def _readable(field):
    return "({},{})".format(field[0] + 1, field[1] + 1)
