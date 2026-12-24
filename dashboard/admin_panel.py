from analytics.statistics import overview
from services.game_service import game

def snapshot():
    s = overview()
    s["cards_sold"] = len(game.sold)
    s["players"] = len(game.user_cards)
    s["running"] = game.running
    s["winners"] = len(game.winners)
    return s
