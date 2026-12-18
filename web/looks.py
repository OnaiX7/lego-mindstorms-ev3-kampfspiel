"""Aussehen der Pokémon auf der Webseite. Die Spielwerte stehen in `roster.py`.

`dex` ist die Pokédex-Nummer, mit der die Webseite das Artwork von PokeAPI lädt.
Bilder liegen nicht in diesem Repository (Rechte bei den Rechteinhabern).
"""

# id: (Pokédex-Nummer, Typen als reine Anzeige, Hintergrundfarbe der Karte)
# Die Typen haben im Spiel keine Wirkung; es gelten die Regeln dieses Projekts.
LOOKS = {
    "bisasam": (1, ("Pflanze", "Gift"), "#cfe9d6"),
    "bisaflor": (3, ("Pflanze", "Gift"), "#c3e4cc"),
    "glumanda": (4, ("Feuer",), "#fbd9c3"),
    "glurak": (6, ("Feuer", "Flug"), "#f9cfb3"),
    "schiggy": (7, ("Wasser",), "#cde6f4"),
    "turtok": (9, ("Wasser",), "#c0def0"),
    "pikachu": (25, ("Elektro",), "#fbeba9"),
    "nidoking": (34, ("Gift", "Boden"), "#e0d2ee"),
    "arkani": (59, ("Feuer",), "#fbd6b8"),
    "machomei": (68, ("Kampf",), "#ecd9cc"),
    "gengar": (94, ("Geist", "Gift"), "#dccfee"),
    "lapras": (131, ("Wasser", "Eis"), "#c9e6ee"),
    "relaxo": (143, ("Normal",), "#e4dfd2"),
    "dragoran": (149, ("Drache", "Flug"), "#f3e0b3"),
    "mewtu": (150, ("Psycho",), "#e6d6f2"),
}
