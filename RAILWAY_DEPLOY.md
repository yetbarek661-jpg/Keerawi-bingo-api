# KEERAWI BINGO v4.7 – Railway only

## GitHub
- Repo bot: Keerawi-bingo-bot (this folder root)
- Web App: Keerawi-bingo → index.html Pages

Username: yakobyawo731-crypto

## Railway Variables
BOT_TOKEN=
ADMIN_IDS=
API_URL= (optional)
API_SECRET= (optional)

Start: python run.py

## v4.7 features
- Prize / ደራሽ = 80% of pot (20% house)
- Deposit: amount → Telebirr | CBE Birr → SMS proof → Admin Accept/Decline
- Telebirr: Yakob 0926918375, Yoseph 0924971444
- CBE: Yakob Yawo 0926918375
- Web App only for cartela (no bot grid)


## Build fix (v4.7.1)
- Never put a file named `logging.py` at repo ROOT (shadows Python stdlib).
- Logger lives at `config/log_setup.py` only.
- Repo root must contain: run.py, app.py, requirements.txt, Procfile, config/, ...
