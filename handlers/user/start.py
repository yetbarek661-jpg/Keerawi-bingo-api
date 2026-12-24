from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes
from core.decorators import private_only
from core.permissions import is_admin
from config.settings import BOT_NAME, TOTAL_CARDS, CARD_PRICE
from services.wallet_service import register, balances
from keyboards.menus import main_menu

WEBAPP_URL = "https://yakobyawo731-crypto.github.io/Keerawi-bingo/"


def play_webapp_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"PLAY {int(CARD_PRICE)}",
            web_app=WebAppInfo(url=WEBAPP_URL),
        )],
    ])


def stake_welcome_text(play_bal: float) -> str:
    return (
        f"Welcome to\n"
        f"**{BOT_NAME}**\n\n"
        f"CHOOSE YOUR STAKE\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"WALLET\n"
        f"**{play_bal:.0f}**\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"up to 4 cards · 40s · {TOTAL_CARDS} · Live board"
    )


@private_only
async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    register(u.id, u.username or "", u.full_name or "")
    bal = balances(u.id)
    print(f"/start {u.id} {u.first_name}")

    await update.message.reply_text(
        f"{BOT_NAME}\nPrivate · Web App",
        reply_markup=main_menu(is_admin(u.id)),
    )
    await update.message.reply_text(
        stake_welcome_text(bal["play"]),
        reply_markup=play_webapp_kb(),
        parse_mode="Markdown",
    )
