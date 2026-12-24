from database.models.user import ensure_user, get_balance, add_balance, deduct_play

def register(uid, username="", name=""):
    ensure_user(uid, username, name)

def balances(uid):
    return get_balance(uid)

def credit_play(uid, amount):
    add_balance(uid, play=amount)

def charge(uid, amount) -> bool:
    return deduct_play(uid, amount)
