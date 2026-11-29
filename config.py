import os

CALENDAR_URL = (
    "https://testcisia.it/calendario.php"
    "?tolc=cents&lingua=inglese"
)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

STATE_FILE = "cisia_state.json"

REQUEST_TIMEOUT = 30
