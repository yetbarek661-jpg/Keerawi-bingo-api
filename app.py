"""
KEERAWI BINGO v4 – High-level multi-user Telegram Bingo
Private individual play | Telebirr | 600 cards | Web App | Pydroid ready
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.chdir(ROOT)

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)
from telegram.request import HTTPXRequest

from config.settings import BOT_TOKEN, ADMIN_IDS, TOTAL_CARDS, BOT_NAME
from config.log_setup import setup_logging
from database.connection import init_db
from services.game_service import game
from handlers.user.start import start_handler
from handlers.game.bingo import on_callback
from handlers.router import text_router

log = setup_logging("app")


async def on_error(update, context: ContextTypes.DEFAULT_TYPE):
    log.error("Exception:", exc_info=context.error)
    print(f"❌ {context.error}")


async def on_webapp_data(update, context: ContextTypes.DEFAULT_TYPE):
    """Receive data from Mini App (PLAY 10 / card select)."""
    try:
        raw = update.effective_message.web_app_data.data
        data = json.loads(raw)
    except Exception as e:
        await update.message.reply_text(f"WebApp data error: {e}")
        return

    uid = update.effective_user.id
    action = data.get("action")

    if action == "buy":
        card = int(data.get("card") or 0)
        ok, msg = game.buy(uid, card)
        if ok:
            await update.message.reply_text(f"✅ {msg}", parse_mode="Markdown")
            cards = game.cards_of(uid)
            await update.message.reply_text(
                f"🃏 **የእርስዎ ካርዶች** ({len(cards)}/4) — ለእርስዎ ብቻ\n"
                f"ለመልቀቅ እንደገና ይጫኑ።",
                parse_mode="Markdown",
            )
            for c in cards:
                await update.message.reply_text(
                    f"```\n{c.display()}\n```",
                    parse_mode="Markdown",
                )
        else:
            await update.message.reply_text(f"⛔ {msg}")

    elif action == "release":
        card = int(data.get("card") or 0)
        ok, msg = game.release(uid, card)
        await update.message.reply_text(("🔓 " if ok else "⛔ ") + msg)

    elif action == "deposit":
        context.user_data["await_deposit"] = True
        await update.message.reply_text(
            "💵 **Deposit**\n\nመጠኑን ይላኩ (ምሳሌ: 50)\n"
            "Telebirr: `0926918375` (Yakob)",
            parse_mode="Markdown",
        )

    elif action == "withdraw":
        await update.message.reply_text("💸 Withdraw – አድሚን ያግኙ።")

    elif action == "mycards":
        cards = game.cards_of(uid)
        if not cards:
            await update.message.reply_text("ካርድ የለዎትም።")
        else:
            await update.message.reply_text(f"📋 የእርስዎ ካርዶች: {len(cards)}")
            for c in cards:
                await update.message.reply_text(
                    f"🃏 **#{c.card_id}**\n```\n{c.display()}\n```",
                    parse_mode="Markdown",
                )

    elif action == "scores":
        if not game.winners:
            await update.message.reply_text("🏆 እስካሁን አሸናፊ የለም።")
        else:
            lines = ["🏆 አሸናፊዎች"] + [f"• `{w['user_id']}` #{w['card_id']}" for w in game.winners]
            await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    elif action == "history":
        await update.message.reply_text(
            f"🕐 Drawn: {len(game.drawn)} | Sold: {len(game.sold)} | Players: {len(game.user_cards)}"
        )

    elif action == "user_sound":
        on = data.get("on", True)
        from services.bot_settings import toggle_user_mute, is_user_muted
        # align mute with preference: on=True means not muted
        muted = is_user_muted(uid)
        if on and muted:
            toggle_user_mute(uid)
        elif (not on) and (not muted):
            toggle_user_mute(uid)
        await update.message.reply_text("🔊 Sound ON" if on else "🔇 Sound OFF")

    elif action == "go_live":
        await update.message.reply_text("🎮 LIVE ተከፍቷል — ቁጥሮች ከቦቱ ይመጣሉ")

    elif action == "leave":
        await update.message.reply_text("🚪 LIVE ወጥተዋል")

    elif action == "refresh":
        await update.message.reply_text(f"🔄 Sold now: {len(game.sold)}/{TOTAL_CARDS}")

    elif action == "selection_start":
        from config.settings import SELECTION_SECONDS
        game.open_selection(int(data.get("seconds") or SELECTION_SECONDS))
        await update.message.reply_text(
            f"⏱️ የመምረጫ ጊዜ: **{SELECTION_SECONDS} ሰከንድ**\nእስከ 4 ካርድ ይምረጡ።",
            parse_mode="Markdown",
        )

    elif action == "selection_done":
        cards = data.get("cards") or []
        await update.message.reply_text(
            f"⏱️ ጊዜ አልቋል። የመረጡት: {cards or '—'}"
        )
        # Auto-start if cards exist and not running
        if game.sold and not game.running:
            ok, msg = game.start()
            await update.message.reply_text(msg)
            if ok:
                from handlers.game.live import draw_loop
                context.application.create_task(draw_loop(context))

    else:
        await update.message.reply_text(f"WebApp: {data}")


async def post_init(app):
    await app.bot.delete_webhook(drop_pending_updates=True)
    me = await app.bot.get_me()
    print(f"✅ @{me.username} | {BOT_NAME} v4")
    print(f"👑 Admins: {ADMIN_IDS}")
    print("👉 Private /start | Web App | Watchdog ON")
    try:
        from tasks.watchdog import watchdog_loop
        app.create_task(watchdog_loop(app))
        print("🛡️ Watchdog started")
    except Exception as e:
        print(f"watchdog skip: {e}")


def main():
    token = (BOT_TOKEN or "").strip()
    if not token or "YOUR_BOT" in token:
        print("❌ Set BOT_TOKEN in .env")
        return

    print("🔄 DB...")
    init_db()
    print("🔄 Cards...")
    game.load()
    print(f"✅ {TOTAL_CARDS} cards | concurrent multi-user")

    req = HTTPXRequest(
        connection_pool_size=16,
        connect_timeout=30,
        read_timeout=30,
        write_timeout=30,
        pool_timeout=30,
    )
    app = (
        Application.builder()
        .token(token)
        .request(req)
        .get_updates_request(req)
        .concurrent_updates(True)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, on_webapp_data))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_router))
    app.add_error_handler(on_error)

    print("📡 Polling (keep screen on)...")
    app.run_polling(
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=True,
        close_loop=False,
    )


if __name__ == "__main__":
    main()
