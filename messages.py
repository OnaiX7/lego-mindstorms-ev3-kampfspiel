"""Alle Texte, die während des Kampfes auf den Displays erscheinen."""

from moves import MoveKind


def announcement(action, viewer):
    """Text während einer Aktion; `viewer` ist der Kämpfer, dessen Display ihn zeigt."""
    if viewer is action.fighter:
        return "{}!".format(action.move.name)
    return "{} nutzt {}".format(action.fighter.name, action.move.name)


def outcome(result):
    """Text direkt nach einer Aktion."""
    action = result.action
    if action.move.kind == MoveKind.HEAL:
        return "{} +{} HP".format(action.fighter.name, result.amount)
    if result.target is None:
        return "Kein Ziel mehr!"
    if not result.hit:
        return "Daneben!"
    text = "Treffer! {} -{}".format(result.target.name, result.amount)
    if result.target_defeated:
        text += " Besiegt!"
    return text
