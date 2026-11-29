import os

CALENDAR_URL = (
    "https://testcisia.it/calendario.php"
    "?tolc=cents&lingua=inglese"
)

SMTP_EMAIL = os.getenv("SMTP_EMAIL", "")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "")
EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT", "")

STATE_FILE = "cisia_state.json"

REQUEST_TIMEOUT = 30
