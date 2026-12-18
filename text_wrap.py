"""Zeilenumbruch für das kleine EV3-Display."""


def wrap_text(text, width):
    """Teilt `text` in Zeilen mit höchstens `width` Zeichen. "\\n" erzwingt einen Umbruch."""
    lines = []
    for paragraph in text.split("\n"):
        lines.extend(_wrap_paragraph(paragraph, width))
    return lines


def _wrap_paragraph(text, width):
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
