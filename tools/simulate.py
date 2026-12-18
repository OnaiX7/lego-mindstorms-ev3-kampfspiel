"""Spielt eine komplette Partie am PC durch (ohne EV3 und ohne Broker).

Aufruf aus dem Projektordner:
    python -m tools.simulate                  # beide Kämpfer spielen zufällig
    python -m tools.simulate --human          # Slot 0 (du) wählt per Tastatur
    python -m tools.simulate --human --solo   # du gegen den Computergegner

Slot 0 nutzt direkt einen ConsoleBody. Slot 1 läuft entweder über
RemoteBody -> LoopbackLink -> BodyServer (also durch das MQTT-Nachrichtenprotokoll, JSON)
oder mit --solo als ComputerBody.
Felder werden als (Spalte, Zeile) ab 1 angezeigt; die Mittellinie liegt zwischen Zeile 3 und 4.
"""

import argparse

from battle import Battle
from body_server import BodyServer
from computer_player import ComputerBody
from game import Game
from remote_body import RemoteBody
from roster import create_fighters
from tools.console_body import ConsoleBody
from tools.loopback_link import LoopbackLink


def build_bodies(battle, human, verbose=True, solo=False):
    first, second = battle.fighters
    host_body = ConsoleBody(first.name, human=human, verbose=verbose)
    if solo:
        return [host_body, ComputerBody(second, battle, _no_pause)]
    player_console = ConsoleBody(second.name, verbose=verbose)
    return [host_body, RemoteBody(LoopbackLink(BodyServer(player_console)))]


def _no_pause(milliseconds):
    pass


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--human", action="store_true", help="Slot 0 per Tastatur steuern")
    parser.add_argument("--solo", action="store_true", help="Slot 1 ist der Computergegner")
    args = parser.parse_args()

    battle = Battle(create_fighters())
    Game(battle, build_bodies(battle, args.human, solo=args.solo)).play()


if __name__ == "__main__":
    main()
