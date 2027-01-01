"""Yandex Cloud Functions entry point for A2S_PLAYER."""

import json
import math
import os
import secrets

import a2s


def response(status, data):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
        "body": json.dumps(data, ensure_ascii=False, allow_nan=False),
    }


def handler(event, context):
    expected = os.getenv("PLAYERS_API_KEY", "").strip()
    if not expected:
        return response(500, {"error": "Missing API key configuration"})

    headers = event.get("headers") or {}
    key = next((v for k, v in headers.items() if k.lower() == "x-api-key"), "")
    if not isinstance(key, str) or not secrets.compare_digest(key.encode(), expected.encode()):
        return response(401, {"error": "Invalid API key"})
    if event.get("httpMethod") != "GET":
        return response(405, {"error": "GET required"})

    server = (event.get("queryStringParameters") or {}).get("server")
    if server not in ("s1", "s2"):
        return response(400, {"error": "Expected server=s1 or server=s2"})

    prefix = server.upper()
    host = os.getenv(f"{prefix}_IP", "").strip()
    try:
        port = int(os.getenv(f"{prefix}_PORT", "0"))
    except ValueError:
        port = 0
    if not host or not 1 <= port <= 65535:
        return response(500, {"error": "Invalid server configuration"})

    try:
        roster = a2s.players((host, port), timeout=5)
    except TimeoutError:
        return response(504, {"error": "A2S timeout"})
    except (OSError, a2s.BrokenMessageError, ValueError):
        return response(502, {"error": "A2S query failed"})

    players = []
    for player in roster:
        if not math.isfinite(player.duration) or player.duration > 2**31 - 1:
            return response(502, {"error": "Invalid A2S duration"})
        players.append({"name": player.name, "duration": max(0, player.duration)})
    return response(200, {"server": server, "players": players})
