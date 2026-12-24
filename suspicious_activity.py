from config.log_setup import setup_logging
log = setup_logging("security")

def flag(user_id: int, reason: str):
    log.warning(f"suspicious user={user_id} reason={reason}")
