from config.settings import ADMIN_IDS

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def can_start_game(user_id: int) -> bool:
    return is_admin(user_id)

def can_confirm_payment(user_id: int) -> bool:
    return is_admin(user_id)
