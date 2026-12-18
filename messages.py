"""Alle Texte, die während des Kampfes auf den Displays erscheinen.

`viewer` ist immer der Kämpfer, dessen Display den Text zeigt. Texte werden
beim Anzeigen umgebrochen; "\\n" erzwingt einen Zeilenumbruch.
"""

WAIT_LABEL = "Warten"


def turn_banner(actor, viewer):
    if viewer is actor:
        return "Dein Zug!"
    return "{} ist dran".format(actor.name)


def movement(actor, viewer):
    if viewer is actor:
        return "Du laeufst"
    return "{} laeuft".format(actor.name)


def announcement(fighter, move, viewer):
    if viewer is fighter:
        return "{}!".format(move.name)
    return "{} nutzt {}".format(fighter.name, move.name)


def outcome(result):
    """Text direkt nach dem Einsatz einer Fähigkeit."""
    if result.move.is_heal:
        return "{} +{} HP".format(result.fighter.name, result.amount)
    text = "Treffer! {} -{}".format(result.target.name, result.amount)
    details = []
    if result.wall_damage:
        details.append("Wand -{}".format(result.wall_damage))
    if result.target_defeated:
        details.append("Besiegt!")
    if details:
        text += "\n" + " ".join(details)
    return text
