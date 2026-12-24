
from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import admin_only, private_only
from services.deposit_service import admin_confirm, admin_decline


@private_only
@admin_only
async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, ref: str):
    r = admin_confirm(ref)
    await update.message.reply_text(r.get("message", str(r)))
    if r.get("ok"):
        try:
            await context.bot.send_message(
                r["user_id"],
                f"✅ Your transaction is accepted!\n+{r['amount']:.0f} ብር PLAY WALLET ገብቷል።",
            )
        except Exception:
            pass


@private_only
@admin_only
async def decline_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, ref: str):
    r = admin_decline(ref)
    await update.message.reply_text(r.get("message", str(r)))
    if r.get("ok"):
        try:
            await context.bot.send_message(
                r["user_id"],
                "❌ Your transaction is declined!\nእባክዎ እንደገና ይሞክሩ ወይም Support ያግኙ።",
            )
        except Exception:
            pass


async def on_deposit_admin_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline Accept / Decline from admin notification."""
    q = update.callback_query
    await q.answer()
    from core.permissions import is_admin
    if not is_admin(q.from_user.id):
        await q.answer("Admin only", show_alert=True)
        return
    d = q.data
    if d.startswith("dep_ok_"):
        ref = d[7:]
        r = admin_confirm(ref)
        if r.get("ok"):
            await q.edit_message_text(q.message.text + "\n\n✅ ACCEPTED", parse_mode=None)
            try:
                await context.bot.send_message(
                    r["user_id"],
                    f"✅ Your transaction is accepted!\n+{r['amount']:.0f} ብር PLAY WALLET ገብቷል።",
                )
            except Exception:
                pass
        else:
            await q.answer(r.get("message", "fail"), show_alert=True)
    elif d.startswith("dep_no_"):
        ref = d[7:]
        r = admin_decline(ref)
        if r.get("ok"):
            await q.edit_message_text(q.message.text + "\n\n❌ DECLINED", parse_mode=None)
            try:
                await context.bot.send_message(
                    r["user_id"],
                    "❌ Your transaction is declined!",
                )
            except Exception:
                pass
        else:
            await q.answer(r.get("message", "fail"), show_alert=True)
