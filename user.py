from database.connection import get_conn

def ensure_user(user_id, username="", full_name=""):
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,)).fetchone():
            c.execute(
                "INSERT INTO users (user_id, username, full_name) VALUES (?,?,?)",
                (user_id, username or "", full_name or "")
            )

def get_user(user_id):
    with get_conn() as c:
        row = c.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None

def get_balance(user_id):
    u = get_user(user_id)
    if not u:
        return {"play": 0.0, "main": 0.0}
    return {"play": u["play_balance"], "main": u["main_balance"]}

def add_balance(user_id, play=0.0, main=0.0):
    with get_conn() as c:
        c.execute(
            "UPDATE users SET play_balance=play_balance+?, main_balance=main_balance+? WHERE user_id=?",
            (play, main, user_id)
        )

def deduct_play(user_id, amount) -> bool:
    with get_conn() as c:
        row = c.execute("SELECT play_balance FROM users WHERE user_id=?", (user_id,)).fetchone()
        if not row or row["play_balance"] < amount:
            return False
        c.execute("UPDATE users SET play_balance=play_balance-? WHERE user_id=?", (amount, user_id))
        return True

def count_users():
    with get_conn() as c:
        return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
