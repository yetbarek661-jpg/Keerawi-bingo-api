"""Request middleware helpers."""
from config.log_setup import setup_logging
log = setup_logging("middleware")

def log_update(user_id, action: str):
    log.info(f"user={user_id} action={action}")
