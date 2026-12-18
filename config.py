"""Zentrale Konstanten des Spiels (bewusst ohne Hardware-Importe)."""

# --- Spielmodi: (Anzeigename, Teamgröße) ---
GAME_MODES = (
    ("1 gegen 1", 1),
    ("2 gegen 2", 2),
)

# --- Kampfregeln ---
DAMAGE_VARIANCE = 3  # Schaden schwankt um +/- diesen Wert
MIN_DAMAGE = 1

# --- Bluetooth ---
# Name oder MAC-Adresse des Spielleiter-EV3 (siehe README).
HOST_NAME = "ev3dev"
COMMAND_MAILBOX = "commands"
REPLY_MAILBOX = "replies"

# --- Zeiten in Millisekunden ---
POLL_INTERVAL_MS = 20
CONNECT_RETRY_MS = 1000
PING_TIMEOUT_MS = 5000
REPLY_TIMEOUT_MS = 15000
CHOICE_TIMEOUT_MS = 120000  # So lange darf ein Spieler für eine Auswahl brauchen
END_GRACE_MS = 500
ERROR_DISPLAY_MS = 5000
