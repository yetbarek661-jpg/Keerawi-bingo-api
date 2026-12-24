from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import private_only
from database.models.user import get_user
from services.wallet_service import balances

@private_only
async def profile_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    b = balances(update.effective_user.id)
    await update.message.reply_text(
        f"👤 **Profile**\nID: `{update.effective_user.id}`\n"
        f"Play: {b['play']:.2f}\nMain: {b['main']:.2f}",
        parse_mode="Markdown"
    )
