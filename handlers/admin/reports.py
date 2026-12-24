from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from services.game_service import game
from database.models.user import count_users
from config.settings import CARD_PRICE


@private_only
@admin_only
async def daily_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    hist = game.history[-30:]
    rounds = len(hist)
    wins = sum(len(h.get("winners") or []) for h in hist)
    cards = sum(h.get("cards_sold") or 0 for h in hist)
    revenue = cards * float(CARD_PRICE)
    payouts = 0.0
    for h in hist:
        for p in h.get("payouts") or []:
            payouts += float(p.get("amount") or 0)
    lines = [
        "📊 **Admin Report**",
        "━━━━━━━━━━━━━━━━",
        f"🎮 Rounds (memory): **{rounds}**",
        f"🏆 Wins recorded: **{wins}**",
        f"🃏 Cards sold: **{cards}**",
        f"💵 Gross (est.): **{revenue:.0f}** ብር",
        f"💸 Payouts (est.): **{payouts:.0f}** ብር",
        f"📈 Net (est.): **{revenue - payouts:.0f}** ብር",
        f"👥 Users in DB: **{count_users()}**",
        f"🔄 Current round: **{game.round_id}** | running={game.running}",
        f"💰 Current pot: **{game.pot_amount():.0f}**",
        "━━━━━━━━━━━━━━━━",
    ]
    if hist:
        lines.append("🕐 Last rounds:")
        for h in hist[-5:]:
            w = h.get("winners") or []
            names = ", ".join(f"{x.get('username','?')}#{x.get('card_id')}" for x in w) or "—"
            lines.append(f"• R{h.get('round_id')}: {names}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
