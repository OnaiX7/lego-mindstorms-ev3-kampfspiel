"""Das Spielfeld: Koordinaten, Himmelsrichtungen und Wege. Reine Geometrie.

Ein Feld ist ein Tupel (Spalte, Zeile), gezählt ab 0 von links oben (Ansicht
von oben, wie auf der Skizze). NORTH zeigt nach oben, EAST nach rechts.
"""

from config import BOARD_COLUMNS, BOARD_ROWS, FIELD_DEPTH_CM, FIELD_WIDTH_CM, TAPE_WIDTH_CM

NORTH, EAST, SOUTH, WEST = 0, 1, 2, 3
HEADINGS = (NORTH, EAST, SOUTH, WEST)

_STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))  # (Spalte, Zeile) je Richtung


def step(position, heading):
    """Das Nachbarfeld in Blickrichtung `heading` (kann außerhalb des Feldes liegen)."""
    d_column, d_row = _STEPS[heading]
    return (position[0] + d_column, position[1] + d_row)


def is_on_board(position):
    return 0 <= position[0] < BOARD_COLUMNS and 0 <= position[1] < BOARD_ROWS


def distance(first, second):
    """Wie viele Schritte (nur waagerecht/senkrecht) zwischen zwei Feldern liegen."""
    return abs(first[0] - second[0]) + abs(first[1] - second[1])


def turn_angle(from_heading, to_heading):
    """Drehung in Grad von einer Blickrichtung in die andere: +90 = rechts, -90 = links."""
    return ((to_heading - from_heading + 1) % 4 - 1) * 90


def heading_towards(origin, target):
    """Die Richtung, in der `target` von `origin` aus überwiegend liegt."""
    d_column = target[0] - origin[0]
    d_row = target[1] - origin[1]
    if abs(d_row) >= abs(d_column):
        return SOUTH if d_row > 0 else NORTH
    return EAST if d_column > 0 else WEST


def pitch_mm(heading):
    """Abstand von Feldmitte zu Feldmitte (Feld + Klebeband) in Fahrtrichtung `heading`."""
    field_cm = FIELD_WIDTH_CM if heading in (EAST, WEST) else FIELD_DEPTH_CM
    return (field_cm + TAPE_WIDTH_CM) * 10


def reachable_paths(start, max_steps, blocked):
    """Alle Felder, die in höchstens `max_steps` Schritten erreichbar sind.

    Liefert ein Dict Feld -> Liste der Richtungen des kürzesten Weges. Das Feld
    `blocked` (der Gegner) darf nicht betreten werden und versperrt den Weg.
    """
    paths = {start: []}
    frontier = [start]
    for _ in range(max_steps):
        next_frontier = []
        for position in frontier:
            for heading in HEADINGS:
                neighbor = step(position, heading)
                if is_on_board(neighbor) and neighbor != blocked and neighbor not in paths:
                    paths[neighbor] = paths[position] + [heading]
                    next_frontier.append(neighbor)
        frontier = next_frontier
    return paths


def legs_for(start_heading, headings):
    """Fahrbefehle für einen Weg: je Feld [Drehung in Grad, Feldabstand in mm]."""
    legs = []
    current = start_heading
    for heading in headings:
        legs.append([turn_angle(current, heading), pitch_mm(heading)])
        current = heading
    return legs
