from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import private_only
from services.wallet_service import balances

@private_only
async def wallet_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    b = balances(update.effective_user.id)
    await update.message.reply_text(
        f"💰 **ዋሌት**\n\nPLAY: **{b['play']:.2f}** ብር\nMAIN: **{b['main']:.2f}** ብር",
        parse_mode="Markdown"
    )
