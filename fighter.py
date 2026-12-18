"""Ein Kämpfer: Werte und Lebenspunkte, keine Spielregeln, keine Hardware."""


class Fighter:
    def __init__(self, slot, name, max_hp, speed, moves):
        self.slot = slot    # 0 = Spielleiter-EV3, 1 = Mitspieler-EV3
        self.name = name
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed  # Höhere Werte handeln früher in der Runde
        self.moves = moves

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
