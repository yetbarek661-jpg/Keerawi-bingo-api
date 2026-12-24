"""Runtime toggles: AUTO mode, global sound, per-user mute. Persisted to disk."""
import json
import os
from config.settings import STORAGE

_PATH = os.path.join(STORAGE, "bot_settings.json")

_DEFAULT = {
    "auto_mode": True,      # continuous game cycle
    "sound_enabled": True,  # Amharic voice when calling numbers
    "user_mute": {},        # str(user_id) -> True if muted
}


def _load() -> dict:
    if os.path.exists(_PATH):
        try:
            with open(_PATH, encoding="utf-8") as f:
                data = json.load(f)
            out = dict(_DEFAULT)
            out.update({k: data[k] for k in _DEFAULT if k in data})
            if "user_mute" not in out or not isinstance(out["user_mute"], dict):
                out["user_mute"] = {}
            return out
        except Exception:
            pass
    return dict(_DEFAULT)


def _save(data: dict):
    os.makedirs(STORAGE, exist_ok=True)
    tmp = _PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, _PATH)


def get_settings() -> dict:
    return _load()


def is_auto() -> bool:
    return bool(_load().get("auto_mode", True))


def is_sound() -> bool:
    return bool(_load().get("sound_enabled", True))


def toggle_auto() -> bool:
    d = _load()
    d["auto_mode"] = not d.get("auto_mode", True)
    _save(d)
    return d["auto_mode"]


def toggle_sound() -> bool:
    d = _load()
    d["sound_enabled"] = not d.get("sound_enabled", True)
    _save(d)
    return d["sound_enabled"]


def set_auto(on: bool):
    d = _load()
    d["auto_mode"] = bool(on)
    _save(d)


def set_sound(on: bool):
    d = _load()
    d["sound_enabled"] = bool(on)
    _save(d)


def is_user_muted(uid: int) -> bool:
    return bool(_load().get("user_mute", {}).get(str(uid), False))


def toggle_user_mute(uid: int) -> bool:
    d = _load()
    um = d.setdefault("user_mute", {})
    key = str(uid)
    um[key] = not um.get(key, False)
    _save(d)
    return um[key]


def should_send_voice(uid: int) -> bool:
    """Global sound ON and user not muted."""
    return is_sound() and not is_user_muted(uid)


def status_text() -> str:
    d = _load()
    auto = "🟢 ON" if d.get("auto_mode") else "🔴 OFF"
    snd = "🔊 ON" if d.get("sound_enabled") else "🔇 OFF"
    return (
        f"⚙️ **Bot Controls**\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"🤖 AUTO mode: **{auto}**\n"
        f"   (አሸናፊ → 5s → reset → አዲስ ጨዋታ)\n"
        f"🔊 Sound (ድምፅ): **{snd}**\n"
        f"   (ቁጥር ሲጠራ አማርኛ voice)\n"
        f"━━━━━━━━━━━━━━━━"
    )
