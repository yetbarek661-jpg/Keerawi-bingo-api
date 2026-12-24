from database.connection import get_conn

def pending_deposit_count(user_id: int) -> int:
    with get_conn() as c:
        row = c.execute(
            "SELECT COUNT(*) FROM transactions WHERE user_id=? AND status='pending' AND type='deposit'",
            (user_id,)
        ).fetchone()
        return row[0] if row else 0

def too_many_pending(user_id: int, max_n: int = 5) -> bool:
    return pending_deposit_count(user_id) >= max_n
