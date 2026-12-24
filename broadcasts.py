from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from services.game_service import game

@private_only
@admin_only
async def broadcast_players(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    n = 0
    for uid in game.user_cards:
        try:
            await context.bot.send_message(uid, text)
            n += 1
        except Exception:
            pass
    await update.message.reply_text(f"📢 ለ {n} ተጫዋቾች ተልኳል")
