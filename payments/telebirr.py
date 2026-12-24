
import time
import uuid
from config.settings import (
    TELEBIRR_PHONE, TELEBIRR_HOLDER, TELEBIRR_PHONE_2, TELEBIRR_HOLDER_2,
    CBE_PHONE, CBE_HOLDER, MIN_DEPOSIT, MAX_DEPOSIT,
)
from database.connection import get_conn
from database.models.user import add_balance
from config.log_setup import setup_logging

log = setup_logging("payments")


def _ref() -> str:
    return f"KW{int(time.time())}{uuid.uuid4().hex[:5].upper()}"


def create_pending(user_id: int, amount: float, method: str) -> dict:
    if amount < MIN_DEPOSIT:
        return {"ok": False, "message": f"ዝቅተኛ {MIN_DEPOSIT:.0f} ብር"}
    if amount > MAX_DEPOSIT:
        return {"ok": False, "message": f"ከፍተኛ {MAX_DEPOSIT:.0f} ብር"}
    method = (method or "telebirr").lower()
    if method not in ("telebirr", "cbebirr"):
        return {"ok": False, "message": "ባንክ አማራጭ ልክ አይደለም"}
    ref = _ref()
    with get_conn() as c:
        c.execute(
            "INSERT INTO transactions (user_id,type,amount,status,method,reference,meta) VALUES (?,?,?,?,?,?,?)",
            (user_id, "deposit", amount, "pending", method, ref, ""),
        )
    log.info(f"deposit_pending user={user_id} amount={amount} method={method} ref={ref}")
    return {"ok": True, "reference": ref, "amount": amount, "method": method}


def attach_proof(reference: str, user_id: int, proof: str) -> dict:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM transactions WHERE reference=? AND user_id=? AND status='pending'",
            (reference, user_id),
        ).fetchone()
        if not row:
            return {"ok": False, "message": "Pending deposit አልተገኘም"}
        c.execute(
            "UPDATE transactions SET meta=?, status='awaiting_review' WHERE reference=?",
            (proof[:2000], reference),
        )
    return {
        "ok": True,
        "reference": reference,
        "amount": row["amount"],
        "method": row["method"],
        "user_id": user_id,
        "proof": proof[:2000],
    }


def confirm(reference: str) -> dict:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM transactions WHERE reference=? AND status IN ('pending','awaiting_review')",
            (reference,),
        ).fetchone()
        if not row:
            return {"ok": False, "message": "Pending/review transaction አልተገኘም"}
        c.execute("UPDATE transactions SET status='completed' WHERE reference=?", (reference,))
        add_balance(row["user_id"], play=row["amount"])
        log.info(f"deposit_ok ref={reference} user={row['user_id']} amount={row['amount']}")
        return {
            "ok": True,
            "user_id": row["user_id"],
            "amount": row["amount"],
            "message": f"✅ {row['amount']:.0f} ብር → user {row['user_id']}",
        }


def decline(reference: str) -> dict:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM transactions WHERE reference=? AND status IN ('pending','awaiting_review')",
            (reference,),
        ).fetchone()
        if not row:
            return {"ok": False, "message": "Transaction አልተገኘም"}
        c.execute("UPDATE transactions SET status='declined' WHERE reference=?", (reference,))
        log.info(f"deposit_declined ref={reference} user={row['user_id']}")
        return {
            "ok": True,
            "user_id": row["user_id"],
            "amount": row["amount"],
            "message": f"❌ Declined {row['amount']:.0f} ብር user {row['user_id']}",
        }


def telebirr_instructions(amount: float, ref: str) -> str:
    return (
        f"**BINGO KEERAWI**\n\n"
        f"🏦 ባንክ: **TeleBirr**\n\n"
        f"⚠️ ማሳሰቢያ፡ እባክዎ ከ ቴሌብር ወደ ቴሌብር "
        f"(Telebirr to Telebirr) ብቻ ያስገቡ!\n\n"
        f"💰 መጠን: **{amount:.0f} ብር**\n"
        f"🔖 Ref: `{ref}`\n\n"
        f"እባክዎ ብሩን ወደዚህ አካውንት ያስገቡ:\n"
        f"👤 **{TELEBIRR_HOLDER}**\n"
        f"👉 `{TELEBIRR_PHONE}`\n\n"
        f"👤 **{TELEBIRR_HOLDER_2}**\n"
        f"👉 `{TELEBIRR_PHONE_2}`\n\n"
        f"ከዚያም ካስገባችሁ በኋላ ለስልክዎ የሚገባውን message "
        f"copy አድርጋችሁ ይላኩ!"
    )


def cbe_instructions(amount: float, ref: str) -> str:
    return (
        f"**BINGO KEERAWI**\n\n"
        f"🏦 ባንክ: **CBEBirr**\n\n"
        f"⚠️ ማሳሰቢያ፡ እባክዎ ከ ሲቢኢ ብር ወደ ሲቢኢ ብር "
        f"(CBEBirr to CBEBirr) ብቻ ያስገቡ!\n\n"
        f"💰 መጠን: **{amount:.0f} ብር**\n"
        f"🔖 Ref: `{ref}`\n\n"
        f"እባክዎ ብሩን ወደዚህ አካውንት ያስገቡ:\n"
        f"👤 **{CBE_HOLDER}**\n"
        f"👉 `{CBE_PHONE}`\n\n"
        f"ከዚያም ካስገባችሁ በኋላ ለስልክዎ የሚገባውን message "
        f"copy አድርጋችሁ ይላኩ!"
    )
