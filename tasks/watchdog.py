"""Restart draw cycle if AUTO on, cards sold, but loop not running."""
import asyncio
from config.settings import ADMIN_IDS, MIN_PLAYERS
from services.game_service import game
from services.bot_settings import is_auto


async def watchdog_loop(application, interval: int = 45):
    await asyncio.sleep(20)
    while True:
        try:
            from handlers.game.live import is_cycle_running, draw_loop
            if (
                is_auto()
                and not is_cycle_running()
                and not game.running
                and game.sold
                and game.player_count() >= MIN_PLAYERS
                and game.selection_open is False
            ):
                ok, msg = game.start()
                if ok:
                    for aid in ADMIN_IDS:
                        try:
                            await application.bot.send_message(
                                aid, f"🛡️ Watchdog: auto-restarted cycle\n{msg}"
                            )
                        except Exception:
                            pass
                    # fake context-like object
                    class Ctx:
                        pass
                    ctx = Ctx()
                    ctx.bot = application.bot
                    ctx.application = application
                    application.create_task(draw_loop(ctx))
        except Exception as e:
            print(f"watchdog: {e}")
        await asyncio.sleep(interval)
