"""Main game interactions + draw loop – multi-user capable."""
import asyncio
from telegram import Update
from telegram.ext import ContextTypes
from core.decorators import private_only
from core.permissions import is_admin
from config.settings import TOTAL_CARDS, CARD_PRICE, DRAW_INTERVAL, bingo_letter, AMHARIC
from services.game_service import game
from keyboards.menus import card_grid

@private_only
async def buy_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Open Web App stake screen (no bot cartela grid)."""
    from handlers.user.start import play_webapp_kb, stake_welcome_text
    from services.wallet_service import balances
    bal = balances(update.effective_user.id)
    await update.message.reply_text(
        stake_welcome_text(bal["play"]),
        reply_markup=play_webapp_kb(),
        parse_mode="Markdown",
    )



@private_only
async def my_cards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    cards = game.cards_of(uid)
    if not cards:
        await update.message.reply_text("📭 ካርድ የለዎትም። Play → ካርድ ይምረጡ።")
        return
    await update.message.reply_text(
        f"🃏 **የእርስዎ ካርዶች ብቻ** ({len(cards)}/4)\nሌላ ተጫዋች አያዩም።",
        parse_mode="Markdown",
    )
    for c in cards:
        await update.message.reply_text(
            f"```\n{c.display()}\n```", parse_mode="Markdown"
        )

@private_only
async def status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    st = "▶️ እየሄደ" if game.running else "⏳ መጠባበቅ"
    await update.message.reply_text(
        f"📊 {st}\nተጫዋቾች: {len(game.user_cards)}\n"
        f"ተሽጧል: {len(game.sold)}/{TOTAL_CARDS}\n"
        f"ተጠርቷል: {len(game.drawn)}\nአሸናፊ: {len(game.winners)}"
    )

@private_only
async def winners_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not game.winners:
        await update.message.reply_text("አሸናፊ የለም")
        return
    lines = ["🏆 **አሸናፊዎች**"] + [f"• `{w['user_id']}` #{w['card_id']}" for w in game.winners]
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if update.effective_chat.type != "private":
        await q.answer("Private ብቻ", show_alert=True)
        return
    d, u = q.data, q.from_user

    # Deposit bank choice + admin review
    if d.startswith("dep_bank_") or d == "dep_cancel":
        from handlers.user.deposit import on_deposit_bank
        await on_deposit_bank(update, context)
        return
    if d.startswith("dep_ok_") or d.startswith("dep_no_"):
        from handlers.admin.finance import on_deposit_admin_cb
        await on_deposit_admin_cb(update, context)
        return


    # Stake PLAY button -> open card grid (screenshot 3)
    if d == "stake_play":
        await q.answer()
        from handlers.user.start import play_webapp_kb, stake_welcome_text
        from services.wallet_service import balances
        bal = balances(u.id)
        await q.edit_message_text(
            stake_welcome_text(bal["play"]),
            reply_markup=play_webapp_kb(),
            parse_mode="Markdown",
        )
        return

    
    if d == "rules":
        await q.answer()
        await q.edit_message_text(
            "📖 **Rules**\n\n"
            "1. Deposit via Telebirr\n"
            "2. Play → choose cartela numbers\n"
            "3. Wait for number calls\n"
            "4. Complete a line → BINGO!"
        )
        return

    if d == "back_main":
        await q.answer()
        try:
            await q.message.delete()
        except Exception:
            pass
        return

    if d == "go_deposit":
        await q.answer()
        from handlers.user.deposit import deposit_prompt
        # simulate message context - send new prompt
        await context.bot.send_message(u.id, "💵 Deposit መጠን ይላኩ (ምሳሌ: 50)")
        context.user_data["await_deposit"] = True
        return

    if d == "go_withdraw":
        await q.answer("💸 Withdraw – አድሚን ያግኙ", show_alert=True)
        return

    
    
    if d == "toggle_auto":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        from services.bot_settings import toggle_auto, status_text
        from keyboards.menus import controls_kb
        on = toggle_auto()
        await q.answer("AUTO ON" if on else "AUTO OFF")
        await q.edit_message_text(status_text(), reply_markup=controls_kb(), parse_mode="Markdown")
        return
    if d == "toggle_sound":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        from services.bot_settings import toggle_sound, status_text
        from keyboards.menus import controls_kb
        on = toggle_sound()
        await q.answer("Sound ON" if on else "Sound OFF")
        await q.edit_message_text(status_text(), reply_markup=controls_kb(), parse_mode="Markdown")
        return
    if d == "controls_refresh":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        from services.bot_settings import status_text
        from keyboards.menus import controls_kb
        await q.answer()
        await q.edit_message_text(status_text(), reply_markup=controls_kb(), parse_mode="Markdown")
        return

    if d == "call_pause":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        game.pause()
        await q.answer("⏸️ Paused")
        await q.edit_message_text("⏸️ ቁጥር ጥሪ ቆሟል", reply_markup=__import__("handlers.admin.games", fromlist=["call_control_kb"]).call_control_kb())
        return
    if d == "call_resume":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        game.resume()
        await q.answer("▶️ Resume")
        await q.edit_message_text("▶️ ቁጥር ጥሪ ቀጥሏል", reply_markup=__import__("handlers.admin.games", fromlist=["call_control_kb"]).call_control_kb())
        return
    if d == "call_stop":
        from core.permissions import is_admin
        if not is_admin(u.id):
            await q.answer("Admin ብቻ", show_alert=True)
            return
        game.stop()
        await q.answer("⏹️ Stopped")
        await q.edit_message_text("⏹️ ጨዋታ ቆሟል")
        return

    if d == "close":
        await q.answer(); await q.message.delete(); return
    if d == "sold":
        await q.answer("ተሽጧል 🔒", show_alert=True); return
    if d == "noop":
        await q.answer(); return
    if d == "ref":
        await q.answer("🔄")
        mine = set(game.user_cards.get(u.id, []))
        await q.edit_message_reply_markup(reply_markup=card_grid(set(game.sold), TOTAL_CARDS, 0, mine=mine))
        return
    if d.startswith("pg_"):
        mine = set(game.user_cards.get(u.id, []))
        await q.edit_message_reply_markup(reply_markup=card_grid(set(game.sold), TOTAL_CARDS, int(d.split("_")[1]), mine=mine))
        await q.answer(); return

    if d.startswith("release_"):
        cid = int(d.split("_")[1])
        ok, msg = game.release(u.id, cid)
        await q.answer(msg, show_alert=True)
        mine = set(game.user_cards.get(u.id, []))
        try:
            await q.edit_message_reply_markup(
                reply_markup=card_grid(set(game.sold), TOTAL_CARDS, max(0, (cid-1)//48), mine=mine)
            )
        except Exception:
            pass
        return

    if d.startswith("buy_"):
        cid = int(d.split("_")[1])
        # If already mine, treat as release toggle
        if game.sold.get(cid) == u.id:
            ok, msg = game.release(u.id, cid)
            await q.answer(msg, show_alert=True)
            mine = set(game.user_cards.get(u.id, []))
            try:
                await q.edit_message_reply_markup(
                    reply_markup=card_grid(set(game.sold), TOTAL_CARDS, max(0, (cid-1)//48), mine=mine)
                )
            except Exception:
                pass
            return
        ok, msg = game.buy(u.id, cid)
        await q.answer(msg, show_alert=True)
        mine = set(game.user_cards.get(u.id, []))
        if ok:
            try:
                await q.edit_message_reply_markup(
                    reply_markup=card_grid(set(game.sold), TOTAL_CARDS, max(0, (cid-1)//48), mine=mine)
                )
            except Exception:
                pass
            all_cards = game.cards_of(u.id)
            await context.bot.send_message(
                u.id,
                f"🃏 **የእርስዎ ካርዶች** ({len(all_cards)}/4) — ለእርስዎ ብቻ\n"
                f"እንደገና ለመልቀቅ ግራጫውን ቁጥር ይጫኑ።",
                parse_mode="Markdown",
            )
            for c in all_cards:
                await context.bot.send_message(
                    u.id,
                    f"```\n{c.display()}\n```",
                    parse_mode="Markdown",
                )
        return
