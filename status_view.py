"""Alles, was ein Display während des Kampfes anzeigt, in einem Objekt."""


class StatusView:
    def __init__(self, name, hp, max_hp, position, enemy_position, text):
        self.name = name
        self.hp = hp
        self.max_hp = max_hp
        self.position = position              # Feld des eigenen Roboters
        self.enemy_position = enemy_position  # Feld des Gegners
        self.text = text                      # aktuelle Aktion bzw. Ergebnis

    def to_args(self):
        """Als Liste für die Übertragung per JSON."""
        return [
            self.name,
            self.hp,
            self.max_hp,
            list(self.position),
            list(self.enemy_position),
            self.text,
        ]


def status_from_args(args):
    name, hp, max_hp, position, enemy_position, text = args
    return StatusView(name, hp, max_hp, tuple(position), tuple(enemy_position), text)
