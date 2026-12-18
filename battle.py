"""Die Kampfregeln für ein 1-gegen-1 auf dem Feld. Reine Logik: keine Ein-/Ausgabe, keine Hardware.

Ein Zug besteht aus Laufen (bis zu `move_points` Felder) und danach einer
Fähigkeit oder Warten. Wer als Nächstes dran ist, entscheidet die Zeitleiste:
Jede Fähigkeit verzögert den nächsten Zug ihres Anwenders unterschiedlich lang.
"""

import board
import randomness
from config import DAMAGE_VARIANCE, MIN_DAMAGE, TIME_SCALE, WAIT_DELAY, WALL_DAMAGE


class ActionResult:
    """Was aus dem Einsatz einer Fähigkeit geworden ist."""

    def __init__(self, fighter, move, target, amount):
        self.fighter = fighter
        self.move = move
        self.target = target  # wer die Wirkung abbekommen hat (bei Heilung der Anwender)
        self.amount = amount  # verursachter Schaden bzw. geheilte HP
        self.wall_damage = 0  # Zusatzschaden durch den Aufprall an der Wand
        self.push_legs = []   # Fahrbefehle für den weggeschleuderten Roboter (leer = nicht bewegt)

    @property
    def target_defeated(self):
        return not self.target.is_alive


class Battle:
    def __init__(self, fighters, rng=randomness):
        self._first, self._second = fighters  # genau zwei Kämpfer
        self._rng = rng

    @property
    def fighters(self):
        return [self._first, self._second]

    def opponent_of(self, fighter):
        return self._second if fighter is self._first else self._first

    def winner(self):
        """Der Kämpfer, der als einziger noch lebt, sonst None."""
        if not self._second.is_alive:
            return self._first
        if not self._first.is_alive:
            return self._second
        return None

    # --- Zeitleiste -------------------------------------------------------

    def next_fighter(self):
        """Wer als Nächstes dran ist: kleinste Zeit, bei Gleichstand der Schnellere."""
        return min(self.fighters, key=lambda fighter: (fighter.time, -fighter.speed, fighter.slot))

    def turn_cost(self, fighter, move):
        """Wie weit der Zug den Kämpfer auf der Zeitleiste nach hinten schiebt (`move` None = Warten)."""
        delay = WAIT_DELAY if move is None else move.delay
        return delay * TIME_SCALE // fighter.speed

    def end_turn(self, fighter, move):
        """Verbucht die Dauer des Zuges. `move` ist None, wenn der Kämpfer nur gewartet hat."""
        fighter.time += self.turn_cost(fighter, move)

    # --- Laufen und Drehen ------------------------------------------------

    def reachable_fields(self, fighter):
        """Dict Feld -> Weg (Liste von Richtungen). Das Feld des Gegners ist gesperrt."""
        blocked = self.opponent_of(fighter).position
        return board.reachable_paths(fighter.position, fighter.move_points, blocked)

    def move(self, fighter, headings):
        """Setzt den Kämpfer entlang `headings` um und liefert die Fahrbefehle für seinen Roboter."""
        legs = board.legs_for(fighter.heading, headings)
        for heading in headings:
            fighter.position = board.step(fighter.position, heading)
        if headings:
            fighter.heading = headings[-1]
        return legs

    def face_opponent(self, fighter):
        """Dreht den Kämpfer zum Gegner. Liefert den Drehwinkel in Grad (0 = schon richtig)."""
        heading = board.heading_towards(fighter.position, self.opponent_of(fighter).position)
        angle = board.turn_angle(fighter.heading, heading)
        fighter.heading = heading
        return angle

    # --- Fähigkeiten ------------------------------------------------------

    def usable_moves(self, fighter, position=None):
        """Fähigkeiten, die den Gegner vom Feld `position` aus (Standard: aktuelles Feld) erreichen."""
        origin = fighter.position if position is None else position
        enemy_position = self.opponent_of(fighter).position
        return [move for move in fighter.moves if move.reaches(origin, enemy_position)]

    def resolve(self, fighter, move):
        """Wendet die Fähigkeit an. Voraussetzung: `move` ist laut `usable_moves` einsetzbar."""
        if move.is_heal:
            return ActionResult(fighter, move, fighter, fighter.heal(move.power))
        target = self.opponent_of(fighter)
        result = ActionResult(fighter, move, target, target.take_damage(self._roll_damage(move.power)))
        if move.knockback and target.is_alive:
            self._knock_back(result, fighter)
        return result

    def _knock_back(self, result, attacker):
        """Schleudert das Opfer vom Angreifer weg; an der Wand gibt es Zusatzschaden."""
        target = result.target
        direction = board.heading_towards(attacker.position, target.position)
        headings = []
        blocked_steps = 0
        position = target.position
        for _ in range(result.move.knockback):
            neighbor = board.step(position, direction)
            if board.is_on_board(neighbor):
                headings.append(direction)
                position = neighbor
            else:
                blocked_steps += 1
        result.push_legs = board.legs_for(target.heading, headings)
        target.position = position
        if headings:
            target.heading = direction
        result.wall_damage = target.take_damage(WALL_DAMAGE * blocked_steps)

    def _roll_damage(self, power):
        variation = self._rng.randint(-DAMAGE_VARIANCE, DAMAGE_VARIANCE)
        return max(MIN_DAMAGE, power + variation)
