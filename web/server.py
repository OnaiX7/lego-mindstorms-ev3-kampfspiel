"""Webserver für den Kampf: liefert die Seite aus und nimmt die Klicks der Spieler an.

Starten (im Projektordner):  python -m web.server
Die Seite steuert das Spiel; die Roboter-EV3 hängen per MQTT daran (siehe README).
"""

import argparse
import os
import socket

from flask import Flask, jsonify, request, send_from_directory

import config
from moves import MOVES
from protocol import LinkError
from roster import POKEMON_IDS, create_fighter, start_field
from web.hub import NoPendingPrompt
from web.looks import LOOKS
from web.match import MatchManager, SetupError
from web.pc_mqtt_link import PcHostLink, robot_label

_STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_LONG_POLL_SECONDS = 25


def create_app(manager):
    app = Flask(__name__, static_folder=_STATIC, static_url_path="/static")

    @app.get("/")
    def index():
        return send_from_directory(_STATIC, "index.html")

    @app.get("/api/setup")
    def setup():
        return jsonify(_setup_info())

    @app.get("/api/state")
    def state():
        return jsonify(_state(manager, request.args))

    @app.post("/api/match")
    def start_match():
        try:
            manager.start(request.get_json(silent=True))
        except SetupError as error:
            return _error(str(error), 400)
        except LinkError as error:
            return _error(str(error), 503)
        return jsonify({"ok": True, "matchId": manager.match_id})

    @app.post("/api/match/stop")
    def stop_match():
        manager.stop()
        return jsonify({"ok": True})

    @app.post("/api/destination")
    def choose_destination():
        data = request.get_json(silent=True) or {}
        return _answer(manager, "destination", data.get("slot"), data.get("field"))

    @app.post("/api/move")
    def choose_move():
        data = request.get_json(silent=True) or {}
        return _answer(manager, "move", data.get("slot"), data.get("index"))

    @app.get("/api/robots")
    def robots():
        try:
            return jsonify({"robots": manager.check_robots()})
        except LinkError as error:
            return _error(str(error), 409)

    return app


def _error(message, status):
    return jsonify({"error": message}), status


def _answer(manager, kind, slot, value):
    match = manager.match
    if match is None or slot not in (0, 1):
        return _error("Es läuft kein Kampf.", 409)
    try:
        match.hub.answer(kind, slot, value)
    except NoPendingPrompt as error:
        return _error(str(error), 409)
    except ValueError as error:
        return _error(str(error), 400)
    return jsonify({"ok": True})


def _state(manager, args):
    """Aktueller Stand. Mit `version` wartet die Anfrage, bis sich etwas ändert (Long-Polling)."""
    match = manager.match
    if match is None:
        return {"phase": "idle", "matchId": 0, "version": 0}
    hub = match.hub
    since = _as_int(args.get("since"))
    if _as_int(args.get("matchId")) == manager.match_id:
        hub.wait_for_change(_as_int(args.get("version")), _LONG_POLL_SECONDS)
    else:
        since = 0  # neuer Kampf: alle Ereignisse von vorn
    snapshot = hub.snapshot(since)
    snapshot["matchId"] = manager.match_id
    return snapshot


def _as_int(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        return -1


def _setup_info():
    """Alles Unveränderliche, das die Seite einmal braucht: Feld, Fähigkeiten, Kämpfer."""
    return {
        "robots": [robot_label(0), robot_label(1)],
        "board": {
            "columns": config.BOARD_COLUMNS,
            "rows": config.BOARD_ROWS,
            "starts": [list(start_field(0)), list(start_field(1))],
            "wallDamage": config.WALL_DAMAGE,
        },
        "moves": {
            move.id: {
                "id": move.id,
                "name": move.name,
                "pattern": move.pattern,
                "reach": move.reach,
                "power": move.power,
                "delay": move.delay,
                "knockback": move.knockback,
                "heal": move.is_heal,
            }
            for move in MOVES.values()
        },
        "characters": [_character_info(character_id) for character_id in POKEMON_IDS],
        "timeScale": config.TIME_SCALE,
    }


def _character_info(character_id):
    fighter = create_fighter(0, character_id)
    dex, types, tone = LOOKS[character_id]
    return {
        "id": character_id,
        "name": fighter.name,
        "dex": dex,
        "types": list(types),
        "tone": tone,
        "hp": fighter.max_hp,
        "speed": fighter.speed,
        "movePoints": fighter.move_points,
        "moves": [move.id for move in fighter.moves],
    }


def lan_address():
    """Die IP-Adresse dieses PCs im lokalen Netz (es wird kein Paket gesendet), sonst None."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()


def main():
    parser = argparse.ArgumentParser(description="Webseite für den EV3-Kampf")
    parser.add_argument("--host", default="0.0.0.0",
                        help="Adresse, an der die Seite lauscht (Standard 0.0.0.0: auch aus dem Netz "
                             "erreichbar; 127.0.0.1: nur dieser PC)")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--broker", default=config.MQTT_BROKER_IP,
                        help="IP-Adresse des MQTT-Brokers (Standard: config.py)")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="Tempo der Animationen im Bildschirm-Modus (1 = normal, 0.5 = doppelt so schnell)")
    arguments = parser.parse_args()

    def create_link(slot):
        return PcHostLink(slot, host=arguments.broker)

    app = create_app(MatchManager(create_link, speed=arguments.speed))
    if arguments.host == "0.0.0.0":
        print("Webseite auf diesem PC:  http://127.0.0.1:{}".format(arguments.port))
        address = lan_address()
        if address:
            print("Webseite im Netzwerk:    http://{}:{}   (für Handys und andere PCs)".format(address, arguments.port))
        print("Achtung: Die Seite hat keinen Login. Nur in einem vertrauten Netz verwenden.")
    else:
        print("Webseite: http://{}:{}".format(arguments.host, arguments.port))
    app.run(host=arguments.host, port=arguments.port, threaded=True)


if __name__ == "__main__":
    main()
