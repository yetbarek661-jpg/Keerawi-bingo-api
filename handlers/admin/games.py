from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from services.game_service import game
from config.settings import SELECTION_SECONDS, MIN_PLAYERS


def call_control_kb():
    from services.bot_settings import is_sound, is_auto
    snd = "🔊 Sound ON" if is_sound() else "🔇 Sound OFF"
    auto = "🤖 AUTO ON" if is_auto() else "🤖 AUTO OFF"
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⏸️ Pause", callback_data="call_pause"),
            InlineKeyboardButton("▶️ Resume", callback_data="call_resume"),
        ],
        [
            InlineKeyboardButton(snd, callback_data="toggle_sound"),
            InlineKeyboardButton(auto, callback_data="toggle_auto"),
        ],
        [InlineKeyboardButton("⏹️ Stop Game", callback_data="call_stop")],
    ])


@private_only
@admin_only
async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if game.player_count() < MIN_PLAYERS:
        await update.message.reply_text(
            f"👥 ቢያንስ {MIN_PLAYERS} ተጫዋች ያስፈልጋል (አሁን: {game.player_count()})"
        )
        return
    ok, msg = game.start()
    await update.message.reply_text(msg)
    if ok:
        from handlers.game.live import draw_loop
        context.application.create_task(draw_loop(context))


@private_only
@admin_only
async def stop_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game.stop()
    await update.message.reply_text("⏹️ ቆሟል (ዑደት ይቆማል)")


@private_only
@admin_only
async def reset_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game.stop()
    game.reset_cartelas()
    await update.message.reply_text("🔄 Reset — ካርዶች FREE (ታሪክ ተጠብቋል)")


@private_only
@admin_only
async def open_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok, msg = game.open_selection(SELECTION_SECONDS)
    await update.message.reply_text(msg)
    if ok:
        context.application.create_task(_selection_then_start(context))


async def _selection_then_start(context: ContextTypes.DEFAULT_TYPE):
    import asyncio
    from handlers.game.live import draw_loop
    await asyncio.sleep(SELECTION_SECONDS + 1)
    if game.running:
        return
    game.close_selection()
    if not game.sold:
        for aid in __import__("config.settings", fromlist=["ADMIN_IDS"]).ADMIN_IDS:
            try:
                await context.bot.send_message(aid, "⚠️ ካርድ አልተመረጠም")
            except Exception:
                pass
        return
    ok, msg = game.start()
    if ok:
        context.application.create_task(draw_loop(context))
