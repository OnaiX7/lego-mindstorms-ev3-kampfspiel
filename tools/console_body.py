"""Körper für den PC: Ausgabe auf der Konsole, Auswahl per Tastatur oder Zufall."""

import randomness
from fighter_body import FighterBody


class ConsoleBody(FighterBody):
    def __init__(self, label, human=False, verbose=True, rng=randomness):
        self._label = label
        self._human = human
        self._verbose = verbose
        self._rng = rng

    def show_status(self, name, hp, max_hp, action_text):
        self._say("HP {:>3}/{:<3} | {}".format(hp, max_hp, action_text))

    def choose_move(self, move_names):
        return self._choose("Aktion waehlen", move_names)

    def choose_target(self, target_names):
        return self._choose("Ziel waehlen", target_names)

    def perform(self, move_id):
        self._say("   *** fuehrt '{}' aus (Bewegung + Sound) ***".format(move_id))

    def show_result(self, has_won):
        self._say("GEWONNEN!" if has_won else "VERLOREN...")

    def _choose(self, title, options):
        if not self._human:
            return self._rng.randint(0, len(options) - 1)
        print("[{}] {}:".format(self._label, title))
        for number, option in enumerate(options, 1):
            print("  {}) {}".format(number, option))
        while True:
            answer = input("> ")
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return int(answer) - 1

    def _say(self, text):
        if self._verbose:
            print("[{:<5}] {}".format(self._label, text))
