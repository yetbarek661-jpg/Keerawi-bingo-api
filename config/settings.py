import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "8256315984").split(",") if x.strip().isdigit()]

BOT_NAME = "KEERAWI BINGO"
VERSION = "4.7.0"
TOTAL_CARDS = 600
CARD_PRICE = 10.0
MAX_CARDS_PER_USER = 4
DRAW_INTERVAL = 3
SELECTION_SECONDS = 40  # cartela pick time
MIN_PLAYERS = 1  # min distinct players to auto-start (raise to 2+)
PRIZE_PERCENT = 80.0  # winners; 20% house
NEAR_BINGO_ALERT = True  # notify when 1 number away
COUNTDOWN_MARKS = [30, 10, 5]  # selection countdown seconds

MIN_DEPOSIT = 10.0
MAX_DEPOSIT = 50000.0

# Telebirr (Owner)
TELEBIRR_PHONE = "0926918375"
TELEBIRR_HOLDER = "Yakob"
TELEBIRR_PHONE_2 = "0924971444"
TELEBIRR_HOLDER_2 = "Yoseph"
CBE_PHONE = "0926918375"
CBE_HOLDER = "Yakob Yawo"
HOUSE_PERCENT = 20.0

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORAGE = os.path.join(BASE_DIR, "storage")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
CARDS_DIR = os.path.join(STORAGE, "cards")
AUDIO_DIR = os.path.join(STORAGE, "audio")
DB_PATH = os.path.join(STORAGE, "bingo.db")

for d in [STORAGE, LOGS_DIR, CARDS_DIR, AUDIO_DIR,
          os.path.join(STORAGE, "winners"), os.path.join(STORAGE, "receipts"),
          os.path.join(STORAGE, "exports"), os.path.join(STORAGE, "backups")]:
    os.makedirs(d, exist_ok=True)

AMHARIC = {
    i: n for i, n in enumerate([
        "", "አንድ", "ሁለት", "ሦስት", "አራት", "አምስት", "ስድስት", "ሰባት", "ስምንት", "ዘጠኝ", "አስር",
        "አስራ አንድ", "አስራ ሁለት", "አስራ ሦስት", "አስራ አራት", "አስራ አምስት", "አስራ ስድስት", "አስራ ሰባት",
        "አስራ ስምንት", "አስራ ዘጠኝ", "ሃያ", "ሃያ አንድ", "ሃያ ሁለት", "ሃያ ሦስት", "ሃያ አራት", "ሃያ አምስት",
        "ሃያ ስድስት", "ሃያ ሰባት", "ሃያ ስምንት", "ሃያ ዘጠኝ", "ሰላሳ", "ሰላሳ አንድ", "ሰላሳ ሁለት", "ሰላሳ ሦስት",
        "ሰላሳ አራት", "ሰላሳ አምስት", "ሰላሳ ስድስት", "ሰላሳ ሰባት", "ሰላሳ ስምንት", "ሰላሳ ዘጠኝ", "አርባ",
        "አርባ አንድ", "አርባ ሁለት", "አርባ ሦስት", "አርባ አራት", "አርባ አምስት", "አርባ ስድስት", "አርባ ሰባት",
        "አርባ ስምንት", "አርባ ዘጠኝ", "ሃምሳ", "ሃምሳ አንድ", "ሃምሳ ሁለት", "ሃምሳ ሦስት", "ሃምሳ አራት",
        "ሃምሳ አምስት", "ሃምሳ ስድስት", "ሃምሳ ሰባት", "ሃምሳ ስምንት", "ሃምሳ ዘጠኝ", "ስልሳ", "ስልሳ አንድ",
        "ስልሳ ሁለት", "ስልሳ ሦስት", "ስልሳ አራት", "ስልሳ አምስት", "ስልሳ ስድስት", "ስልሳ ሰባት", "ስልሳ ስምንት",
        "ስልሳ ዘጠኝ", "ሰባ", "ሰባ አንድ", "ሰባ ሁለት", "ሰባ ሦስት", "ሰባ አራት", "ሰባ አምስት"
    ], 0)
}

def bingo_letter(n: int) -> str:
    if 1 <= n <= 15: return "B"
    if 16 <= n <= 30: return "I"
    if 31 <= n <= 45: return "N"
    if 46 <= n <= 60: return "G"
    if 61 <= n <= 75: return "O"
    return "?"
