from database.connection import get_conn

def total_revenue():
    with get_conn() as c:
        return c.execute(
            "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE status='completed' AND type='deposit'"
        ).fetchone()[0]
