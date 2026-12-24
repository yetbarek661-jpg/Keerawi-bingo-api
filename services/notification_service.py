"""Amharic number calling + optional voice (gTTS)."""
import os
from config.settings import AMHARIC, bingo_letter, AUDIO_DIR

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False


def number_to_amharic(n: int) -> str:
    letter = bingo_letter(n)
    amh = AMHARIC.get(n, str(n))
    return f"{letter} {amh}"


def call_text(n: int) -> str:
    letter = bingo_letter(n)
    amh = AMHARIC.get(n, str(n))
    return f"🎱 **{letter}-{n}**\n🔊 {letter} {amh}"


def generate_amharic_audio(n: int) -> str | None:
    """Return path to mp3 or None if gTTS unavailable."""
    if not HAS_GTTS:
        return None
    os.makedirs(AUDIO_DIR, exist_ok=True)
    path = os.path.join(AUDIO_DIR, f"n_{n}.mp3")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    try:
        text = number_to_amharic(n)
        tts = gTTS(text=text, lang="am")
        tts.save(path)
        return path
    except Exception as e:
        print(f"TTS error: {e}")
        return None
