import html
import requests

from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    CALENDAR_URL,
    REQUEST_TIMEOUT
)


def send_message(text):
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing")

    if not TELEGRAM_CHAT_ID:
        raise RuntimeError("TELEGRAM_CHAT_ID is missing")

    url = (
        "https://api.telegram.org/"
        f"bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    )

    response = requests.post(
        url,
        data={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(f"Telegram error: {result}")

    return result


def build_notification(session):
    university = html.escape(
        session.get("UNIVERSITÀ", "Unknown")
    )

    city = html.escape(
        session.get("CITTÀ", "Unknown")
    )

    modality = html.escape(
        session.get("MODALITÀ", "Unknown")
    )

    exam_date = html.escape(
        session.get("DATA TEST", "Unknown")
    )

    deadline = html.escape(
        session.get("FINE ISCRIZIONI", "Unknown")
    )

    seats = html.escape(
        session.get("POSTI", "---")
    )

    status = html.escape(
        session.get("STATO", "Unknown")
    )

    return (
        "🔔 <b>CISIA CENT-S: места доступны!</b>\n\n"
        f"🏛 <b>Университет:</b> {university}\n"
        f"📍 <b>Город:</b> {city}\n"
        f"🖥 <b>Формат:</b> {modality}\n"
        f"📅 <b>Дата экзамена:</b> {exam_date}\n"
        f"⏳ <b>Окончание регистрации:</b> {deadline}\n"
        f"🎟 <b>Места:</b> {seats}\n"
        f"📌 <b>Статус:</b> {status}\n\n"
        f'<a href="{CALENDAR_URL}">Открыть календарь CISIA</a>'
    )


def send_notification(session):
    message = build_notification(session)
    send_message(message)
