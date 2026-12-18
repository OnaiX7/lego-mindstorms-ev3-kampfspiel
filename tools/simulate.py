"""Spielt eine komplette Partie am PC durch (ohne EV3 und ohne Broker).

Aufruf aus dem Projektordner:
    python -m tools.simulate           # beide Kämpfer spielen zufällig
    python -m tools.simulate --human   # Slot 0 (du) wählt per Tastatur

Slot 0 nutzt direkt einen ConsoleBody. Slot 1 läuft über
RemoteBody -> LoopbackLink -> BodyServer, also durch das MQTT-Nachrichtenprotokoll (JSON).
"""

import argparse

from battle import Battle
from body_server import BodyServer
from game import Game
from remote_body import RemoteBody
from roster import create_fighters
from tools.console_body import ConsoleBody
from tools.loopback_link import LoopbackLink


def build_bodies(fighters, human, verbose=True):
    host_body = ConsoleBody(fighters[0].name, human=human, verbose=verbose)
    player_console = ConsoleBody(fighters[1].name, verbose=verbose)
    return [host_body, RemoteBody(LoopbackLink(BodyServer(player_console)))]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--human", action="store_true", help="Slot 0 per Tastatur steuern")
    args = parser.parse_args()

    fighters = create_fighters()
    Game(Battle(fighters), build_bodies(fighters, args.human)).play()


if __name__ == "__main__":
    main()
