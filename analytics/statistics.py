from database.models.user import count_users
from database.connection import get_conn

def overview():
    with get_conn() as c:
        deposits = c.execute(
            "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='deposit' AND status='completed'"
        ).fetchone()[0]
        pending = c.execute(
            "SELECT COUNT(*) FROM transactions WHERE status='pending'"
        ).fetchone()[0]
    return {
        "users": count_users(),
        "completed_deposits": deposits,
        "pending_tx": pending,
    }
