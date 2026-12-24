from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from dashboard.admin_panel import snapshot

@private_only
@admin_only
async def dashboard_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s = snapshot()
    await update.message.reply_text(
        f"📡 **Dashboard**\n"
        f"Users: {s['users']}\n"
        f"Revenue: {s['completed_deposits']:.0f} ብር\n"
        f"Pending TX: {s['pending_tx']}\n"
        f"Cards sold: {s['cards_sold']}\n"
        f"Players: {s['players']}\n"
        f"Running: {s['running']}\n"
        f"Winners: {s['winners']}",
        parse_mode="Markdown"
    )
