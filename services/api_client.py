"""Push game events to KEERAWI shared API (optional)."""
import os
import json
import urllib.request
import urllib.error
from config.log_setup import setup_logging

log = setup_logging("api")

API_URL = os.getenv("API_URL", "").rstrip("/")
API_SECRET = os.getenv("API_SECRET", "").strip()


def enabled() -> bool:
    return bool(API_URL and API_SECRET)


def _post(path: str, body: dict) -> dict | None:
    if not enabled():
        return None
    url = f"{API_URL}{path}"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-API-Key": API_SECRET,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        log.info(f"api_post {path} fail: {e}")
        return None


def push_start(round_id: int, pot: float, stake: float, players: list):
    return _post(
        "/api/start",
        {
            "round_id": round_id,
            "pot": pot,
            "stake": stake,
            "players": players,
        },
    )


def push_call(number: int, round_id: int = None):
    body = {"number": int(number)}
    if round_id:
        body["round_id"] = round_id
    return _post("/api/call", body)


def push_buy(card_id: int, user_id: int):
    return _post("/api/buy", {"card_id": int(card_id), "user_id": int(user_id)})


def push_reset():
    return _post("/api/reset", {})


def push_end(message: str = ""):
    return _post("/api/end", {"message": message})
