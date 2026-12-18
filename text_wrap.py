"""Zeilenumbruch für das kleine EV3-Display."""


def wrap_text(text, width):
    """Teilt `text` an Leerzeichen in Zeilen mit höchstens `width` Zeichen."""
    lines = []
    current = ""
    for word in text.split(" "):
        candidate = word if not current else current + " " + word
        if len(candidate) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
        current = word[:width]
    if current:
        lines.append(current)
    return lines
