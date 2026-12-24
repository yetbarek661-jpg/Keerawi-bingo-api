"""Basic anti-cheat hooks."""
def validate_card_claim(user_id, card_id, sold_map) -> bool:
    return sold_map.get(card_id) == user_id
