"""Simple in-process scheduler placeholders for bonuses / cleanup."""
import asyncio
from config.log_setup import setup_logging
log = setup_logging("scheduler")

async def daily_cleanup():
    log.info("Daily cleanup tick")

async def run_periodic(interval_sec: int, coro_factory):
    while True:
        try:
            await coro_factory()
        except Exception as e:
            log.error(f"Periodic task error: {e}")
        await asyncio.sleep(interval_sec)
