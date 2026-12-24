from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from database.models.user import count_users

@private_only
@admin_only
async def users_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"👥 Users: {count_users()}")
