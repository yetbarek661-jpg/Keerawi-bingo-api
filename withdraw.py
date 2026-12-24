from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import private_only

@private_only
async def withdraw_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("💸 Withdrawal – አድሚን ያግኙ።")
