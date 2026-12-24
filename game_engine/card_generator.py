"""
Secure Bingo card generation for KEERAWI BINGO.
- Uses secrets (CSPRNG) instead of random
- Unique cards only (fingerprint set)
- Optional HMAC token so clients cannot forge card ownership
- Server is the only source of truth
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from typing import Dict, List, Optional, Set, Tuple

from config.settings import TOTAL_CARDS, CARDS_DIR, BASE_DIR

# Secret for card tokens (set in .env as CARD_HMAC_SECRET for production)
_HMAC_SECRET = os.getenv("CARD_HMAC_SECRET", "").encode() or None


def _get_hmac_key() -> bytes:
    global _HMAC_SECRET
    if _HMAC_SECRET:
        return _HMAC_SECRET
    key_path = os.path.join(BASE_DIR, "storage", ".card_secret")
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            _HMAC_SECRET = f.read()
            return _HMAC_SECRET
    # Generate once and persist
    _HMAC_SECRET = secrets.token_bytes(32)
    os.makedirs(os.path.dirname(key_path), exist_ok=True)
    with open(key_path, "wb") as f:
        f.write(_HMAC_SECRET)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass
    return _HMAC_SECRET


def card_token(card_id: int, user_id: int) -> str:
    """Unforgeable token binding card_id to user_id."""
    msg = f"{card_id}:{user_id}".encode()
    return hmac.new(_get_hmac_key(), msg, hashlib.sha256).hexdigest()[:16]


def verify_card_token(card_id: int, user_id: int, token: str) -> bool:
    expected = card_token(card_id, user_id)
    return hmac.compare_digest(expected, token or "")


def _fingerprint(grid: List[List]) -> str:
    """Stable unique fingerprint of a 5x5 grid."""
    raw = json.dumps(grid, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _secure_sample(population: List[int], k: int) -> List[int]:
    """Cryptographically secure sample without replacement."""
    pool = list(population)
    out = []
    for _ in range(k):
        idx = secrets.randbelow(len(pool))
        out.append(pool.pop(idx))
    return out


def _one_grid() -> List[List]:
    """One valid 75-ball bingo grid; center FREE."""
    cols = [
        _secure_sample(list(range(1, 16)), 5),
        _secure_sample(list(range(16, 31)), 5),
        _secure_sample(list(range(31, 46)), 5),
        _secure_sample(list(range(46, 61)), 5),
        _secure_sample(list(range(61, 76)), 5),
    ]
    grid = [[cols[j][i] for j in range(5)] for i in range(5)]
    grid[2][2] = "FREE"
    return grid


class BingoCard:
    def __init__(self, card_id: int, grid: List[List], fingerprint: str = ""):
        self.card_id = card_id
        self.grid = grid
        self.fingerprint = fingerprint or _fingerprint(grid)
        self.marked = [[False] * 5 for _ in range(5)]
        self.marked[2][2] = True

    def mark(self, n: int) -> bool:
        for i in range(5):
            for j in range(5):
                if self.grid[i][j] == n:
                    self.marked[i][j] = True
                    return True
        return False

    def has_line(self) -> bool:
        for i in range(5):
            if all(self.marked[i]) or all(self.marked[r][i] for r in range(5)):
                return True
        return (
            all(self.marked[i][i] for i in range(5))
            or all(self.marked[i][4 - i] for i in range(5))
        )

    def display(self) -> str:
        lines = [
            "╔═══════════════════╗",
            "║  B   I   N   G   O ║",
            "╠═══════════════════╣",
        ]
        for i, row in enumerate(self.grid):
            cells = []
            for j, v in enumerate(row):
                if v == "FREE" or (i == 2 and j == 2):
                    cells.append(" X " if self.marked[i][j] else " ★ ")
                elif self.marked[i][j]:
                    cells.append(f"[{v:2d}]")
                else:
                    cells.append(f" {v:2d} ")
            lines.append("║" + "".join(cells) + "║")
        lines.append("╚═══════════════════╝")
        lines.append(f"     Card #{self.card_id}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "card_id": self.card_id,
            "grid": self.grid,
            "fingerprint": self.fingerprint,
        }


def generate_all(n: int = TOTAL_CARDS, force: bool = False) -> List[BingoCard]:
    """
    Generate n unique secure cards. Cached on disk with integrity check.
    force=True regenerates (e.g. after compromised deck).
    """
    path = os.path.join(CARDS_DIR, "cards.json")
    meta_path = os.path.join(CARDS_DIR, "cards.meta.json")

    if not force and os.path.exists(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
            if len(data) >= n:
                cards = [
                    BingoCard(d["card_id"], d["grid"], d.get("fingerprint", ""))
                    for d in data[:n]
                ]
                # Verify uniqueness
                fps = [c.fingerprint for c in cards]
                if len(fps) == len(set(fps)):
                    return cards
        except Exception:
            pass

    print(f"🔐 Generating {n} secure unique cards...")
    cards: List[BingoCard] = []
    seen: Set[str] = set()
    attempts = 0
    max_attempts = n * 50

    while len(cards) < n and attempts < max_attempts:
        attempts += 1
        grid = _one_grid()
        fp = _fingerprint(grid)
        if fp in seen:
            continue
        seen.add(fp)
        cards.append(BingoCard(len(cards) + 1, grid, fp))

    if len(cards) < n:
        raise RuntimeError(f"Could only generate {len(cards)}/{n} unique cards")

    os.makedirs(CARDS_DIR, exist_ok=True)
    payload = [c.to_dict() for c in cards]
    # Atomic-ish write
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    os.replace(tmp, path)

    deck_hash = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "count": len(cards),
                "deck_hash": deck_hash,
                "generator": "secrets+sha256",
            },
            f,
            indent=2,
        )

    print(f"✅ {len(cards)} secure cards | deck_hash={deck_hash[:16]}...")
    return cards


def get_card(cards: List[BingoCard], card_id: int) -> Optional[BingoCard]:
    for c in cards:
        if c.card_id == card_id:
            return c
    return None
