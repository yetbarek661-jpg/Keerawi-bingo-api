from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from config.settings import ADMIN_IDS
from core.exceptions import Unauthorized

def admin_only(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *a, **kw):
        uid = update.effective_user.id if update.effective_user else 0
        if uid not in ADMIN_IDS:
            if update.effective_message:
                await update.effective_message.reply_text("⛔ አድሚን ብቻ።")
            raise Unauthorized("Admin only")
        return await func(update, context, *a, **kw)
    return wrapper

def private_only(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *a, **kw):
        if update.effective_chat and update.effective_chat.type != "private":
            if update.effective_message:
                await update.effective_message.reply_text(
                    "🔒 KEERAWI BINGO የግል ቻት ብቻ ነው። ቦቱን በግል ይክፈቱ።"
                )
            return
        return await func(update, context, *a, **kw)
    return wrapper
