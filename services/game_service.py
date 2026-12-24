"""Game state: secure cards, private ownership, history, auto rounds."""
import random
import time
from typing import Dict, List, Optional

from game_engine.card_generator import BingoCard, generate_all, card_token
from config.settings import TOTAL_CARDS, MAX_CARDS_PER_USER, SELECTION_SECONDS, CARD_PRICE, PRIZE_PERCENT
from config.log_setup import setup_logging
from services import api_client
from database.models.user import get_user

log = setup_logging("games")


class GameService:
    def __init__(self):
        self.cards: List[BingoCard] = []
        self.sold: Dict[int, int] = {}  # card_id -> user_id
        self.user_cards: Dict[int, List[int]] = {}
        self.drawn: List[int] = []
        self.pool: List[int] = []
        self.running = False
        self.paused = False
        self.winners: List[dict] = []
        self.round_id = 0
        self.selection_open = True
        self.selection_deadline: Optional[float] = None
        # Preserved across rounds
        self.history: List[dict] = []

    def load(self):
        self.cards = generate_all(TOTAL_CARDS)
        log.info(f"Loaded {len(self.cards)} cards")

    def username_of(self, uid: int) -> str:
        u = get_user(uid)
        if not u:
            return f"user_{uid}"
        name = (u.get("username") or "").strip()
        if name:
            return f"@{name}" if not name.startswith("@") else name
        full = (u.get("full_name") or "").strip()
        return full or f"user_{uid}"

    def open_selection(self, seconds: int = None):
        if self.running:
            return False, "ጨዋታ እየሄደ ነው"
        seconds = seconds if seconds is not None else SELECTION_SECONDS
        self.selection_open = True
        self.selection_deadline = time.time() + seconds
        return True, f"⏱️ ካርድ መምረጥ: {seconds} ሰከንድ"

    def selection_left(self) -> int:
        if not self.selection_deadline:
            return 0
        return max(0, int(self.selection_deadline - time.time()))

    def close_selection(self):
        self.selection_open = False
        self.selection_deadline = None

    def buy(self, uid: int, cid: int):
        """Purchase cartela – requires PLAY wallet balance >= CARD_PRICE."""
        from services.wallet_service import balances, charge, credit_play

        if self.running:
            return False, "ጨዋታ እየሄደ ነው"
        if not self.selection_open:
            return False, "⏱️ የመምረጫ ጊዜ አልቋል"
        if self.selection_deadline and time.time() > self.selection_deadline:
            self.selection_open = False
            return False, "⏱️ የመምረጫ ጊዜ አልቋል"
        if cid < 1 or cid > TOTAL_CARDS:
            return False, f"1–{TOTAL_CARDS} ብቻ"
        if cid in self.sold:
            owner = self.sold[cid]
            if owner == uid:
                return False, f"#{cid} አስቀድሞ የእርስዎ ነው — ለመልቀቅ እንደገና ይጫኑ"
            return False, f"#{cid} ተሽጧል"
        owned = self.user_cards.get(uid, [])
        if len(owned) >= MAX_CARDS_PER_USER:
            return False, f"ከፍተኛ {MAX_CARDS_PER_USER} ካርድ ብቻ"
        if not any(c.card_id == cid for c in self.cards):
            return False, "ካርድ አልተገኘም"

        # Wallet check
        bal = balances(uid)
        if bal.get("play", 0) < float(CARD_PRICE):
            return False, "የCartela ምርጫ ለማድረግ በWallet ውስጥ በቂ ቀሪ ሂሳብ የለዎትም።"

        if not charge(uid, float(CARD_PRICE)):
            return False, "የCartela ምርጫ ለማድረግ በWallet ውስጥ በቂ ቀሪ ሂሳብ የለዎትም።"

        self.sold[cid] = uid
        self.user_cards.setdefault(uid, []).append(cid)
        tok = card_token(cid, uid)
        log.info(f"card_sold card={cid} user={uid} token={tok[:8]}...")
        try:
            api_client.push_buy(cid, uid)
        except Exception:
            pass
        left = MAX_CARDS_PER_USER - len(self.user_cards[uid])
        play_left = balances(uid).get("play", 0)
        return True, f"✅ #{cid} ገዝተዋል! (ቀርቷል: {left} | PLAY: {play_left:.0f})"

    def release(self, uid: int, cid: int):
        """Unselect own cartela – refund PLAY, free for others."""
        from services.wallet_service import credit_play, balances

        if self.running:
            return False, "ጨዋታ እየሄደ ነው — መልቀቅ አይቻልም"
        if cid not in self.sold:
            return False, f"#{cid} አልተመረጠም"
        if self.sold[cid] != uid:
            return False, "ይህ ካርድ የእርስዎ አይደለም"
        del self.sold[cid]
        owned = self.user_cards.get(uid, [])
        if cid in owned:
            owned.remove(cid)
        credit_play(uid, float(CARD_PRICE))
        log.info(f"card_released card={cid} user={uid}")
        try:
            # optional: push reset of sold list via buy with 0 not available; ignore
            pass
        except Exception:
            pass
        play_left = balances(uid).get("play", 0)
        return True, f"🔓 #{cid} ተለቅቋል (ተመላሽ +{int(CARD_PRICE)} | PLAY: {play_left:.0f})"

    def cards_of(self, uid: int) -> List[BingoCard]:
        ids = set(self.user_cards.get(uid, []))
        return [c for c in self.cards if c.card_id in ids]

    def start(self):
        if self.running:
            return False, "አስቀድሞ እየሄደ"
        if not self.sold:
            return False, "ካርድ የለም — መጀመሪያ ካርድ ይምረጡ"
        self.selection_open = False
        self.selection_deadline = None
        self.running = True
        self.paused = False
        self.drawn = []
        self.pool = list(range(1, 76))
        random.shuffle(self.pool)
        self.winners = []
        self.round_id += 1
        for c in self.cards:
            c.marked = [[False] * 5 for _ in range(5)]
            c.marked[2][2] = True
        log.info(f"round_started id={self.round_id} players={len(self.user_cards)}")
        return True, f"🎮 ጨዋታ #{self.round_id} ተጀምሯል!"

    def draw(self) -> Optional[int]:
        if self.paused or not self.running:
            return None
        if not self.pool:
            return None
        n = self.pool.pop()
        self.drawn.append(n)
        for cid in self.sold:
            card = next((c for c in self.cards if c.card_id == cid), None)
            if card:
                card.mark(n)
        return n

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False


    def pot_amount(self) -> float:
        return len(self.sold) * float(CARD_PRICE)

    def prize_total(self) -> float:
        return round(self.pot_amount() * float(PRIZE_PERCENT) / 100.0, 2)

    def player_count(self) -> int:
        return len(self.user_cards)

    def near_bingo(self) -> list:
        """Cards that need only 1 more number for a line (excluding already winners)."""
        won = {w["card_id"] for w in self.winners}
        result = []
        for cid, uid in list(self.sold.items()):
            if cid in won:
                continue
            card = next((c for c in self.cards if c.card_id == cid), None)
            if not card:
                continue
            # count unfilled cells per line
            lines = []
            for i in range(5):
                lines.append([card.marked[i][j] for j in range(5)])
                lines.append([card.marked[j][i] for j in range(5)])
            lines.append([card.marked[i][i] for i in range(5)])
            lines.append([card.marked[i][4 - i] for i in range(5)])
            for line in lines:
                missing = sum(1 for x in line if not x)
                if missing == 1:
                    result.append({"user_id": uid, "card_id": cid})
                    break
        return result

    def pay_winners(self) -> list:
        """Split prize_total among winner cards; credit play wallet. Returns payout list."""
        from services.wallet_service import credit_play
        if not self.winners:
            return []
        total = self.prize_total()
        n = len(self.winners)
        each = round(total / n, 2) if n else 0
        paid = []
        for w in self.winners:
            try:
                credit_play(w["user_id"], each)
                paid.append({**w, "amount": each})
                log.info(f"payout user={w['user_id']} card={w['card_id']} amount={each}")
            except Exception as e:
                log.info(f"payout_fail {w}: {e}")
        return paid

    def check_winners(self) -> List[dict]:
        new, won = [], {w["card_id"] for w in self.winners}
        for cid, uid in list(self.sold.items()):
            if cid in won:
                continue
            card = next((c for c in self.cards if c.card_id == cid), None)
            if card and card.has_line():
                info = {
                    "user_id": uid,
                    "card_id": cid,
                    "username": self.username_of(uid),
                    "round_id": self.round_id,
                    "drawn_count": len(self.drawn),
                }
                self.winners.append(info)
                new.append(info)
                log.info(f"bingo user={uid} card={cid}")
        return new

    def save_round_to_history(self, reason: str = "bingo"):
        """Preserve previous game results."""
        entry = {
            "round_id": self.round_id,
            "reason": reason,
            "winners": list(self.winners),
            "drawn": list(self.drawn),
            "players": len(self.user_cards),
            "cards_sold": len(self.sold),
            "ts": time.time(),
        }
        self.history.append(entry)
        # Keep last 50 rounds in memory
        if len(self.history) > 50:
            self.history = self.history[-50:]
        log.info(f"history_saved round={self.round_id} winners={len(self.winners)}")
        return entry

    def stop(self):
        self.running = False
        self.paused = False
        log.info("round_stopped")

    def reset_cartelas(self):
        """
        Free all cartelas for next game. Does NOT clear history.
        Previous results stay in self.history.
        """
        self.running = False
        self.paused = False
        self.selection_open = True
        self.selection_deadline = None
        self.sold.clear()
        self.user_cards.clear()
        self.drawn.clear()
        self.winners.clear()
        self.pool = list(range(1, 76))
        random.shuffle(self.pool)
        for c in self.cards:
            c.marked = [[False] * 5 for _ in range(5)]
            c.marked[2][2] = True
        log.info("cartelas_reset free for next game")

    def reset(self):
        """Admin full reset of current round state (history kept)."""
        self.reset_cartelas()
        log.info("admin_reset")


game = GameService()
