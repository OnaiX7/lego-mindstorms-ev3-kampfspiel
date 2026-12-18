"""Spielt eine komplette Partie am PC durch (ohne EV3).

Aufruf aus dem Projektordner:
    python -m tools.simulate                 # 1 gegen 1, alle spielen zufällig
    python -m tools.simulate --team-size 2   # 2 gegen 2
    python -m tools.simulate --human         # Slot 0 (du) wählt per Tastatur

Slot 0 nutzt direkt einen ConsoleBody. Alle anderen Slots laufen über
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
    console_bodies = [
        ConsoleBody(fighter.name, human=human and fighter.slot == 0, verbose=verbose)
        for fighter in fighters
    ]
    servers = {slot: BodyServer(console_bodies[slot]) for slot in range(1, len(fighters))}
    link = LoopbackLink(servers)
    return [console_bodies[0]] + [RemoteBody(link, slot) for slot in range(1, len(fighters))]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--team-size", type=int, choices=(1, 2), default=1)
    parser.add_argument("--human", action="store_true", help="Slot 0 per Tastatur steuern")
    args = parser.parse_args()

    fighters = create_fighters(args.team_size)
    bodies = build_bodies(fighters, args.human)
    Game(fighters, bodies, Battle(fighters)).play()


if __name__ == "__main__":
    main()
