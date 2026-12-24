"""
KEERAWI BINGO v3.2 live cycle
+ min players, prize pool, countdown, near-bingo, auto/sound aware
"""
import asyncio
from telegram.ext import ContextTypes
from config.settings import (
    ADMIN_IDS, DRAW_INTERVAL, SELECTION_SECONDS, TOTAL_CARDS,
    MIN_PLAYERS, CARD_PRICE, COUNTDOWN_MARKS, NEAR_BINGO_ALERT,
)
from services.game_service import game
from services.notification_service import call_text, generate_amharic_audio
from services.bot_settings import should_send_voice, is_auto, is_sound
from services import api_client

_cycle_lock = False


def format_drawn_board() -> str:
    drawn = set(game.drawn)
    lines = ["📋 **ተጠርተው ያሉ ቁጥሮች (1–75)**", ""]
    row = []
    for n in range(1, 76):
        cell = f"[{n:02d}]" if n in drawn else f" {n:02d} "
        row.append(cell)
        if n % 10 == 0:
            lines.append("".join(row))
            row = []
    if row:
        lines.append("".join(row))
    lines.append(f"\n✅ ተጠርቷል: **{len(drawn)}**/75 | 💰 ደራሽ: **{game.prize_total():.0f}** ብር (80%)")
    return "\n".join(lines)


def format_winners_announcement(winners: list, paid: list) -> str:
    lines = [
        "🏆🏆🏆 **አሸናፊ(ዎች)!** 🏆🏆🏆",
        f"🎮 ጨዋታ #{game.round_id}",
        f"💰 ደራሽ: **{game.prize_total():.0f}** ብር (80% of pot {game.pot_amount():.0f})",
        "━━━━━━━━━━━━━━━━",
    ]
    pay_map = {p["card_id"]: p.get("amount", 0) for p in (paid or [])}
    for i, w in enumerate(winners, 1):
        uname = w.get("username") or f"user_{w['user_id']}"
        amt = pay_map.get(w["card_id"], 0)
        lines.append(
            f"{i}. 👤 **{uname}**\n"
            f"   🃏 Cartela **#{w['card_id']}**\n"
            f"   🆔 Card ID: `{w['card_id']}` | User: `{w['user_id']}`\n"
            f"   💵 Prize: **{amt:.0f}** ብር"
        )
    lines.append("━━━━━━━━━━━━━━━━")
    lines.append("⏱️ ከ **5 ሰከንድ** በኋላ አዲስ ጨዋታ...")
    return "\n".join(lines)


async def send_player_cards(bot, uid: int, title: str = None):
    cards = game.cards_of(uid)
    if not cards:
        return
    await bot.send_message(
        uid, title or f"🃏 **የእርስዎ ካርዶች** ({len(cards)}/4)", parse_mode="Markdown"
    )
    for c in cards:
        await bot.send_message(uid, f"```\n{c.display()}\n```", parse_mode="Markdown")


async def broadcast(bot, user_ids, text):
    for uid in user_ids:
        try:
            await bot.send_message(uid, text, parse_mode="Markdown")
        except Exception:
            pass


async def announce_start(context: ContextTypes.DEFAULT_TYPE):
    players = list(game.user_cards.keys())
    pot = game.pot_amount()
    for uid in players:
        try:
            await context.bot.send_message(
                uid,
                f"🎮 **ጨዋታ #{game.round_id} ተጀምሯል!**\n"
                f"📦 የእርስዎ ካርዶች: **{len(game.cards_of(uid))}**\n"
                f"💰 ደራሽ: **{game.prize_total():.0f}** ብር (80%) | 👥 Players: {len(players)}\n"
                f"🎱 ቁጥሮች በየ {DRAW_INTERVAL}s",
                parse_mode="Markdown",
            )
            await send_player_cards(context.bot, uid)
        except Exception as e:
            print(f"announce {uid}: {e}")
    for aid in ADMIN_IDS:
        try:
            from handlers.admin.games import call_control_kb
            await context.bot.send_message(
                aid,
                f"🎛 LIVE #{game.round_id} | P:{len(players)} | Cards:{len(game.sold)} | Pot:{pot:.0f}",
                reply_markup=call_control_kb(),
            )
        except Exception:
            pass


async def selection_with_countdown(context: ContextTypes.DEFAULT_TYPE, audience: set):
    """Open selection, send countdown marks, wait full window."""
    bot = context.bot
    game.open_selection(SELECTION_SECONDS)
    marks = sorted([m for m in COUNTDOWN_MARKS if 0 < m < SELECTION_SECONDS], reverse=True)
    elapsed_targets = [SELECTION_SECONDS - m for m in marks]
    await broadcast(
        bot,
        audience | set(ADMIN_IDS),
        f"🔄 **አዲስ ዙር**\n"
        f"ካርቴላዎች **FREE** (1–{TOTAL_CARDS})\n"
        f"⏱️ **{SELECTION_SECONDS}s** — እስከ 4 ካርድ\n"
        f"👥 Min players: **{MIN_PLAYERS}** | Stake: {CARD_PRICE:.0f}\n"
        f"🎮 Play / Web App",
    )
    t0 = asyncio.get_event_loop().time()
    sent = set()
    while True:
        left = game.selection_left()
        if left <= 0:
            break
        for mark in marks:
            if left <= mark and mark not in sent:
                sent.add(mark)
                await broadcast(
                    bot,
                    set(game.user_cards.keys()) | set(ADMIN_IDS) | audience,
                    f"⏰ **{mark} ሰከንድ** ቀርቷል! ካርድ ይምረጡ ({len(game.sold)} sold)",
                )
        await asyncio.sleep(1)
    game.close_selection()


async def play_one_round(context: ContextTypes.DEFAULT_TYPE) -> str:
    call_count = 0
    near_sent = set()  # card_ids already alerted
    while game.running:
        if game.paused:
            await asyncio.sleep(1)
            continue

        n = game.draw()
        if n is None:
            return "all_numbers"

        try:
            api_client.push_call(n, game.round_id)
        except Exception:
            pass
        text = call_text(n)
        audio = generate_amharic_audio(n) if is_sound() else None
        call_count += 1
        players = list(game.user_cards.keys())

        for uid in players:
            try:
                if audio and should_send_voice(uid):
                    try:
                        with open(audio, "rb") as f:
                            await context.bot.send_voice(
                                uid, voice=f, caption=text, parse_mode="Markdown"
                            )
                    except Exception:
                        await context.bot.send_message(uid, text, parse_mode="Markdown")
                else:
                    await context.bot.send_message(uid, text, parse_mode="Markdown")

                hit_ids = []
                for c in game.cards_of(uid):
                    for row in c.grid:
                        if n in row:
                            hit_ids.append(c.card_id)
                            break
                if hit_ids:
                    ids = ", ".join(f"#{i}" for i in hit_ids)
                    await context.bot.send_message(
                        uid, f"✅ **{n}** በካርድዎ! → {ids}", parse_mode="Markdown"
                    )
                    for c in game.cards_of(uid):
                        if c.card_id in hit_ids:
                            await context.bot.send_message(
                                uid, f"```\n{c.display()}\n```", parse_mode="Markdown"
                            )
            except Exception as e:
                print(f"draw send {uid}: {e}")

        # Near-bingo alerts (1 away)
        if NEAR_BINGO_ALERT:
            for nb in game.near_bingo():
                cid = nb["card_id"]
                if cid in near_sent:
                    continue
                near_sent.add(cid)
                try:
                    await context.bot.send_message(
                        nb["user_id"],
                        f"🔥 **Almost BINGO!** ካርድ #{cid} — **1 ቁጥር** ብቻ ቀርቷል!",
                        parse_mode="Markdown",
                    )
                except Exception:
                    pass

        if call_count % 5 == 0:
            board = format_drawn_board()
            for uid in players:
                try:
                    await context.bot.send_message(uid, board, parse_mode="Markdown")
                    await send_player_cards(context.bot, uid, "🃏 **ካርዶችዎ**")
                except Exception:
                    pass

        if game.check_winners():
            return "bingo"

        await asyncio.sleep(DRAW_INTERVAL)

    return "stopped"


async def between_rounds(context: ContextTypes.DEFAULT_TYPE, reason: str):
    bot = context.bot
    audience = set(game.user_cards.keys()) | set(ADMIN_IDS)
    winners = list(game.winners)

    paid = []
    if winners:
        paid = game.pay_winners()
        await broadcast(bot, audience, format_winners_announcement(winners, paid))
    else:
        await broadcast(
            bot,
            audience,
            f"🏁 **ጨዋታ #{game.round_id} አበቃ** ({reason})\n"
            f"አሸናፊ የለም።\n⏱️ 5s → አዲስ ዙር...",
        )

    game.save_round_to_history(reason=reason)
    # attach payouts into last history entry
    if game.history and paid:
        game.history[-1]["payouts"] = paid
    game.stop()

    await asyncio.sleep(5)
    game.reset_cartelas()
    try:
        api_client.push_end("round_end")
        api_client.push_reset()
    except Exception:
        pass

    await selection_with_countdown(context, audience)


async def draw_loop(context: ContextTypes.DEFAULT_TYPE):
    global _cycle_lock
    if _cycle_lock:
        print("draw_loop: already running")
        return
    _cycle_lock = True
    try:
        while True:
            if not game.running:
                if game.player_count() < MIN_PLAYERS or not game.sold:
                    break
                ok, msg = game.start()
                if not ok:
                    await broadcast(context.bot, ADMIN_IDS, f"⛔ {msg}")
                    break

            if game.player_count() < MIN_PLAYERS:
                await broadcast(
                    context.bot,
                    set(game.user_cards.keys()) | set(ADMIN_IDS),
                    f"👥 ቢያንስ **{MIN_PLAYERS}** ተጫዋች ያስፈልጋል (አሁን: {game.player_count()})",
                )
                game.stop()
                break

            await announce_start(context)
            try:
                api_client.push_start(
                    game.round_id, game.prize_total(), 10.0,
                    list(game.user_cards.keys()),
                )
            except Exception:
                pass
            reason = await play_one_round(context)

            if reason == "stopped" and not game.winners:
                break

            await between_rounds(context, reason)

            if not is_auto():
                await broadcast(
                    context.bot,
                    ADMIN_IDS,
                    "🤖 AUTO **OFF** — ዑደት ቆሟል። ▶️ Start ወይም AUTO ያብሩ",
                )
                break

            if game.player_count() < MIN_PLAYERS or not game.sold:
                await broadcast(
                    context.bot,
                    ADMIN_IDS,
                    f"⚠️ Min players ({MIN_PLAYERS}) አልተሟላም ወይም ካርድ የለም — ዑደት ቆሟል።",
                )
                break

            ok, msg = game.start()
            if not ok:
                await broadcast(context.bot, ADMIN_IDS, f"⛔ {msg}")
                break
    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"draw_loop error: {e}")
        try:
            await broadcast(context.bot, ADMIN_IDS, f"⚠️ draw_loop error: {e}")
        except Exception:
            pass
    finally:
        _cycle_lock = False
        game.running = False


def is_cycle_running() -> bool:
    return _cycle_lock
