"""Bot factory helpers."""
from telegram.ext import Application
from telegram.request import HTTPXRequest
from config.settings import BOT_TOKEN

def build_application() -> Application:
    request = HTTPXRequest(
        connection_pool_size=16,
        connect_timeout=30.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=30.0,
    )
    return (
        Application.builder()
        .token(BOT_TOKEN)
        .request(request)
        .get_updates_request(request)
        .concurrent_updates(True)  # handle many users
        .build()
    )
