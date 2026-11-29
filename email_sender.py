
import smtplib
from email.message import EmailMessage

from config import (
    SMTP_EMAIL,
    SMTP_APP_PASSWORD,
    EMAIL_RECIPIENT,
    REQUEST_TIMEOUT,
    CALENDAR_URL
)


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465


def build_notification(session):
    university = session.get("УНИВЕРСИТЕТ", "")
    
    # CISIA uses Italian column names.
    university = session.get("UNIVERSITÀ", "Unknown")
    city = session.get("CITTÀ", "Unknown")
    modality = session.get("MODALITÀ", "Unknown")
    exam_date = session.get("DATA TEST", "Unknown")
    deadline = session.get("FINE ISCRIZIONI", "Unknown")
    seats = session.get("POSTI", "---")
    status = session.get("STATO", "Unknown")

    subject = f"CISIA CENT-S: появились места — {university}"

    body = (
        "Обнаружена доступная сессия CISIA CENT-S!\n\n"
        f"Университет: {university}\n"
        f"Город: {city}\n"
        f"Формат: {modality}\n"
        f"Дата экзамена: {exam_date}\n"
        f"Окончание регистрации: {deadline}\n"
        f"Места: {seats}\n"
        f"Статус: {status}\n\n"
        f"Календарь CISIA: {CALENDAR_URL}\n"
    )

    return subject, body


def send_notification(session):
    if not SMTP_EMAIL:
        raise RuntimeError("SMTP_EMAIL is missing")

    if not SMTP_APP_PASSWORD:
        raise RuntimeError("SMTP_APP_PASSWORD is missing")

    if not EMAIL_RECIPIENT:
        raise RuntimeError("EMAIL_RECIPIENT is missing")

    subject, body = build_notification(session)

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = SMTP_EMAIL
    message["To"] = EMAIL_RECIPIENT
    message.set_content(body)

    print(f"Sending email to {EMAIL_RECIPIENT}...")

    with smtplib.SMTP_SSL(
        SMTP_HOST,
        SMTP_PORT,
        timeout=REQUEST_TIMEOUT
    ) as server:
        server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
        server.send_message(message)

    print("Email sent successfully.")
