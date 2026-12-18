"""Ein Kämpfer: Werte, Lebenspunkte und Stellung auf dem Feld. Keine Regeln, keine Hardware."""


class Fighter:
    def __init__(self, slot, name, max_hp, speed, move_points, moves, position, heading):
        self.slot = slot                # 0 = Spielleiter-EV3, 1 = Mitspieler-EV3
        self.name = name
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed              # Je höher, desto kürzer die Wartezeit zwischen den Zügen
        self.move_points = move_points  # Wie viele Felder er pro Zug laufen darf
        self.moves = moves
        self.position = position        # Feld (Spalte, Zeile)
        self.heading = heading          # Blickrichtung des Roboters (siehe board.py)
        self.time = 0                   # Zeitleiste: wer die kleinste Zeit hat, ist dran

    @property
    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        """Zieht HP ab und liefert den tatsächlich verlorenen Betrag."""
        lost = min(amount, self.hp)
        self.hp -= lost
        return lost

    def heal(self, amount):
        """Füllt HP auf (maximal bis max_hp) und liefert den geheilten Betrag."""
        gained = min(amount, self.max_hp - self.hp)
        self.hp += gained
        return gained
