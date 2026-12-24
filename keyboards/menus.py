"""UI keyboards for KEERAWI BINGO."""
from telegram import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from config.settings import TOTAL_CARDS, CARD_PRICE

def main_menu(admin=False):
    """Main reply keyboard: Play, Balance, Deposit, etc."""
    rows = [
        [KeyboardButton("🎮 Play"), KeyboardButton("🃏 የእኔ ካርዶች")],
        [KeyboardButton("💰 Balance"), KeyboardButton("💵 Deposit")],
        [KeyboardButton("📞 Contact Support"), KeyboardButton("📖 Instruction")],
        [KeyboardButton("🎁 Transfer"), KeyboardButton("💸 Withdraw")],
        [KeyboardButton("🔗 Invite"), KeyboardButton("🔇 My Sound")],
    ]
    if admin:
        rows.append([KeyboardButton("⏱️ Selection"), KeyboardButton("▶️ Start Game")])
        rows.append([KeyboardButton("⏹️ Stop"), KeyboardButton("🔄 Reset")])
        rows.append([KeyboardButton("⚙️ Controls"), KeyboardButton("📡 Dashboard")])
        rows.append([KeyboardButton("📊 Report")])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)

def stake_menu():
    """CHOOSE YOUR STAKE – opens Web App only."""
    from telegram import WebAppInfo
    url = "https://yakobyawo731-crypto.github.io/Keerawi-bingo/"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"PLAY {int(CARD_PRICE)}", web_app=WebAppInfo(url=url))],
        [InlineKeyboardButton("📖 Rules", callback_data="rules")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_main")],
    ])

def bottom_nav_hint():
    """Text hint for GAME | SCORES | HISTORY | WALLET | PROFILE."""
    return (
        "━━━━━━━━━━━━━━━━\n"
        "🎮 GAME   🏆 SCORES   🕐 HISTORY\n"
        "💼 WALLET   👤 PROFILE"
    )

def card_grid(sold: set, total: int = None, page: int = 0, per: int = 48, mine: set = None):
    """
    Cartela grid:
    - Free (unselected): black style ⬛n  → buy_n
    - Mine (selected by you): gray ·n·   → release_n (toggle off)
    - Others sold: locked 🔒n            → sold
    """
    if total is None:
        total = TOTAL_CARDS
    mine = mine or set()
    start = page * per + 1
    end = min(start + per - 1, total)
    buttons, row = [], []
    for n in range(start, end + 1):
        if n in mine:
            # selected by current user – gray, click to release
            row.append(InlineKeyboardButton(f"·{n}·", callback_data=f"release_{n}"))
        elif n in sold:
            row.append(InlineKeyboardButton(f"🔒{n}", callback_data="sold"))
        else:
            # free – black
            row.append(InlineKeyboardButton(f"⬛{n}", callback_data=f"buy_{n}"))
        if len(row) == 8:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    pages = max(1, (total + per - 1) // per)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Back", callback_data=f"pg_{page-1}"))
    nav.append(InlineKeyboardButton(f"{page+1}/{pages}", callback_data="noop"))
    if end < total:
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"pg_{page+1}"))
    buttons.append(nav)
    buttons.append([
        InlineKeyboardButton("🔄 Refresh", callback_data="ref"),
        InlineKeyboardButton("❌ Close", callback_data="close"),
    ])
    return InlineKeyboardMarkup(buttons)

def wallet_inline(main_bal: float, play_bal: float):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"MAIN: {main_bal:.0f}", callback_data="noop"),
         InlineKeyboardButton(f"PLAY: {play_bal:.0f}", callback_data="noop")],
        [InlineKeyboardButton("💵 Deposit", callback_data="go_deposit"),
         InlineKeyboardButton("💸 Withdraw", callback_data="go_withdraw")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_main")],
    ])


def controls_kb():
    """Admin AUTO + Sound toggles."""
    from services.bot_settings import is_auto, is_sound
    auto_lbl = "🤖 AUTO: ON ✅" if is_auto() else "🤖 AUTO: OFF ❌"
    snd_lbl = "🔊 Sound: ON" if is_sound() else "🔇 Sound: OFF"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(auto_lbl, callback_data="toggle_auto")],
        [InlineKeyboardButton(snd_lbl, callback_data="toggle_sound")],
        [InlineKeyboardButton("🔄 Refresh", callback_data="controls_refresh")],
        [InlineKeyboardButton("❌ Close", callback_data="close")],
    ])
