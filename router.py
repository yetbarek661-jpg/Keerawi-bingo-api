"""Router – main menu text routing for KEERAWI BINGO."""
from telegram import Update
from telegram.ext import ContextTypes
from core.permissions import is_admin
from handlers.user.wallet import wallet_handler
from handlers.user.deposit import deposit_prompt, process_deposit_amount, process_deposit_proof
from handlers.user.profile import profile_handler
from handlers.game.bingo import buy_prompt, my_cards, status_cmd, winners_cmd
from handlers.admin.games import start_game, stop_game, reset_game, open_selection
from handlers.admin.finance import confirm_payment, decline_payment
from handlers.admin.dashboard import dashboard_cmd
from handlers.admin.reports import daily_report
from keyboards.menus import main_menu, stake_menu, bottom_nav_hint
from config.settings import BOT_NAME, TOTAL_CARDS, CARD_PRICE, TELEBIRR_PHONE, TELEBIRR_HOLDER
from services.wallet_service import balances

async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("🔒 Private chat ብቻ። ቦቱን በግል ይክፈቱ።")
        return

    text = (update.message.text or "").strip()
    uid = update.effective_user.id

    # Deposit amount
    if context.user_data.get("await_deposit") and text.replace(".", "", 1).isdigit():
        context.user_data.pop("await_deposit", None)
        await process_deposit_amount(update, context, float(text))
        return

    # Deposit SMS / proof paste
    if context.user_data.get("await_deposit_proof") and text and not text.startswith("/"):
        await process_deposit_proof(update, context, text)
        return

    # Admin confirm / decline by text
    if text.lower().startswith("confirm ") and is_admin(uid):
        await confirm_payment(update, context, text.split(maxsplit=1)[1].strip())
        return
    if text.lower().startswith("decline ") and is_admin(uid):
        await decline_payment(update, context, text.split(maxsplit=1)[1].strip())
        return

    # === Play → stake + Web App only ===
    if text in ("🎮 Play", "Play", "Play 🎮", "/play"):
        from handlers.user.start import play_webapp_kb, stake_welcome_text
        bal = balances(uid)
        await update.message.reply_text(
            stake_welcome_text(bal["play"]),
            reply_markup=play_webapp_kb(),
            parse_mode="Markdown",
        )
        return

    if text in ("💰 Balance", "Balance"):
        await wallet_handler(update, context)
        return

    if text in ("💵 Deposit", "Deposit"):
        await deposit_prompt(update, context)
        return

    if text in ("📞 Contact Support", "Contact Support"):
        await update.message.reply_text(
            "📞 **Support**\n\nአድሚን ያግኙ ወይም ችግርዎን ይፃፉ።",
            parse_mode="Markdown"
        )
        return

    if text in ("🕐 HISTORY", "History", "HISTORY"):
        from services.game_service import game
        if not game.history:
            await update.message.reply_text("🕐 ታሪክ ባዶ ነው።")
            return
        lines = ["🕐 **የጨዋታ ታሪክ** (የተጠበቀ)\n"]
        for h in game.history[-10:]:
            ws = h.get("winners") or []
            wtxt = ", ".join(
                f"{w.get('username','?')}#{w.get('card_id')}" for w in ws
            ) or "—"
            lines.append(f"• Round {h['round_id']}: {wtxt}")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
        return

    if text in ("📖 Instruction", "Instruction"):
        await update.message.reply_text(
            f"📖 **Instruction – {BOT_NAME}**\n\n"
            f"1. Deposit (Telebirr `{TELEBIRR_PHONE}`)\n"
            f"2. **Play** → PLAY {int(CARD_PRICE)}\n"
            f"3. ካርቴላ ቁጥር ይምረጡ (1–{TOTAL_CARDS})\n"
            f"4. አድሚን ጨዋታ ሲጀምር ቁጥሮች ይጠራሉ\n"
            f"5. Line ሲሞላ → BINGO!\n\n"
            f"👤 Account: **{TELEBIRR_HOLDER}**",
            parse_mode="Markdown"
        )
        return

    if text in ("🎁 Transfer", "Transfer"):
        await update.message.reply_text("🎁 Transfer – በቅርቡ ይገናኛል።")
        return

    if text in ("💸 Withdraw", "Withdraw"):
        await update.message.reply_text(
            "💸 **Withdraw**\n\nለማውጣት አድሚን ያግኙ።",
            parse_mode="Markdown"
        )
        return

    if text in ("🔗 Invite", "Invite"):
        bot_user = context.bot.username or "YakobBingo2026Bot"
        link = f"https://t.me/{bot_user}?start=ref_{uid}"
        await update.message.reply_text(
            f"🔗 **Invite Friends**\n\n`{link}`\n\nሊንኩን ያጋሩ!",
            parse_mode="Markdown"
        )
        return

    # Admin
    if text in ("⏱️ Selection", "⏱️ መምረጫ"):
        await open_selection(update, context)
        return

    if text in ("▶️ Start Game", "▶️ ጀምር"):
        await start_game(update, context)
        return
    if text in ("⏹️ Stop", "⏹️ አቁም"):
        await stop_game(update, context)
        return
    if text in ("🔄 Reset",):
        await reset_game(update, context)
        return
    if text in ("📊 Report", "Report"):
        await daily_report(update, context)
        return

    if text in ("📡 Dashboard",):
        await dashboard_cmd(update, context)
        return

    if text in ("⚙️ Controls", "Controls") and is_admin(uid):
        from services.bot_settings import status_text
        from keyboards.menus import controls_kb
        await update.message.reply_text(status_text(), reply_markup=controls_kb(), parse_mode="Markdown")
        return

    if text in ("🔇 My Sound", "My Sound"):
        from services.bot_settings import toggle_user_mute, is_user_muted
        muted = toggle_user_mute(uid)
        if muted:
            await update.message.reply_text("🔇 የእርስዎ ድምፅ **OFF** — ቁጥር ጥሪ ጽሑፍ ብቻ")
        else:
            await update.message.reply_text("🔊 የእርስዎ ድምፅ **ON** — አማርኛ voice ይሰማል")
        return

    # Legacy / extra
    if text in ("📋 የእኔ ካርዶች", "🃏 የእኔ ካርዶች", "My Cards"):
        await my_cards(update, context)
        return
    if text in ("📊 ሁኔታ", "Status"):
        await status_cmd(update, context)
        return
    if text in ("🏆 አሸናፊዎች", "Scores"):
        await winners_cmd(update, context)
        return
