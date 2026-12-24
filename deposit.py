
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from core.decorators import private_only
from config.settings import MIN_DEPOSIT, MAX_DEPOSIT, ADMIN_IDS
from services.deposit_service import start_deposit, submit_proof
from payments.telebirr import telebirr_instructions, cbe_instructions


def bank_choice_kb():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Telebirr", callback_data="dep_bank_telebirr"),
            InlineKeyboardButton("CBE Birr", callback_data="dep_bank_cbebirr"),
        ],
        [InlineKeyboardButton("Cancel", callback_data="dep_cancel")],
    ])


@private_only
async def deposit_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["await_deposit"] = True
    context.user_data.pop("deposit_amount", None)
    context.user_data.pop("deposit_ref", None)
    context.user_data.pop("await_deposit_proof", None)
    await update.message.reply_text(
        "💸 እባክዎ ማስገባት የሚፈልጉትን የብር መጠን ያስገቡ "
        f"(ለምሳሌ፦ 100)፦\n\n"
        f"ዝቅተኛ: {MIN_DEPOSIT:.0f} | ከፍተኛ: {MAX_DEPOSIT:.0f}"
    )


@private_only
async def process_deposit_amount(update: Update, context: ContextTypes.DEFAULT_TYPE, amount: float):
    if amount < MIN_DEPOSIT or amount > MAX_DEPOSIT:
        await update.message.reply_text(
            f"⛔ መጠን ከ {MIN_DEPOSIT:.0f} እስከ {MAX_DEPOSIT:.0f} ብር መሆን አለበት።"
        )
        context.user_data["await_deposit"] = True
        return
    context.user_data["deposit_amount"] = amount
    context.user_data.pop("await_deposit", None)
    await update.message.reply_text(
        f"💰 መጠን: **{amount:.0f} ብር**\n\n"
        f"🏦 የትኛውን የባንክ አማራጭ መጠቀም ይፈልጋሉ?",
        reply_markup=bank_choice_kb(),
        parse_mode="Markdown",
    )


async def on_deposit_bank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    uid = q.from_user.id

    if d == "dep_cancel":
        context.user_data.pop("deposit_amount", None)
        context.user_data.pop("deposit_ref", None)
        context.user_data.pop("await_deposit_proof", None)
        await q.edit_message_text("❌ Deposit ተሰርዟል።")
        return

    amount = context.user_data.get("deposit_amount")
    if not amount:
        await q.edit_message_text("⛔ መጠን አልተገኘም። እንደገና Deposit ይጫኑ።")
        return

    method = "telebirr" if d == "dep_bank_telebirr" else "cbebirr"
    r = start_deposit(uid, float(amount), method)
    if not r.get("ok"):
        await q.edit_message_text(f"⛔ {r.get('message')}")
        return

    ref = r["reference"]
    context.user_data["deposit_ref"] = ref
    context.user_data["await_deposit_proof"] = True
    context.user_data.pop("deposit_amount", None)

    if method == "telebirr":
        text = telebirr_instructions(float(amount), ref)
    else:
        text = cbe_instructions(float(amount), ref)

    await q.edit_message_text(text, parse_mode="Markdown")


async def process_deposit_proof(update: Update, context: ContextTypes.DEFAULT_TYPE, proof: str):
    """User pasted SMS/proof after transfer."""
    ref = context.user_data.get("deposit_ref")
    uid = update.effective_user.id
    if not ref:
        await update.message.reply_text("⛔ Pending deposit አልተገኘም። Deposit እንደገና ይጀምሩ።")
        context.user_data.pop("await_deposit_proof", None)
        return

    r = submit_proof(uid, ref, proof)
    if not r.get("ok"):
        await update.message.reply_text(f"⛔ {r.get('message')}")
        return

    context.user_data.pop("await_deposit_proof", None)
    context.user_data.pop("deposit_ref", None)

    await update.message.reply_text(
        f"✅ ማረጋገጫ ተልኳል።\n🔖 `{ref}`\n\nአድሚን እየመረመረ ነው — ይጠብቁ።",
        parse_mode="Markdown",
    )

    # Notify admins
    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Accept", callback_data=f"dep_ok_{ref}"),
            InlineKeyboardButton("❌ Decline", callback_data=f"dep_no_{ref}"),
        ]
    ])
    uname = update.effective_user.username or "-"
    name = update.effective_user.full_name or "-"
    admin_msg = (
        f"🔔 **Deposit review**\n\n"
        f"User: `{uid}` @{uname} ({name})\n"
        f"Amount: **{r['amount']:.0f} ብር**\n"
        f"Method: **{r['method']}**\n"
        f"Ref: `{ref}`\n\n"
        f"📄 Proof:\n```\n{proof[:1500]}\n```"
    )
    for aid in ADMIN_IDS:
        try:
            await context.bot.send_message(
                aid, admin_msg, reply_markup=kb, parse_mode="Markdown"
            )
        except Exception:
            pass
