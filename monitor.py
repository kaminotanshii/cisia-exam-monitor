import hashlib
import re
import requests

from bs4 import BeautifulSoup

from config import CALENDAR_URL, REQUEST_TIMEOUT
from storage import load_state, save_state


def normalize(value):
    return re.sub(r"\s+", " ", value or "").strip()


def get_calendar():
    print("Downloading CISIA calendar...")

    response = requests.get(
        CALENDAR_URL,
        headers={
            "User-Agent": "Mozilla/5.0 CISIA-Monitor"
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table")

    if table is None:
        raise RuntimeError("CISIA calendar table not found")

    rows = table.find_all("tr")

    if not rows:
        raise RuntimeError("CISIA calendar table is empty")

    headers = [
        normalize(cell.get_text(" ", strip=True)).upper()
        for cell in rows[0].find_all(["th", "td"])
    ]

    required = [
        "MODALITÀ",
        "UNIVERSITÀ",
        "CITTÀ",
        "POSTI",
        "STATO",
        "DATA TEST"
    ]

    for name in required:
        if name not in headers:
            raise RuntimeError(f"Missing column: {name}")

    sessions = []

    for row in rows[1:]:
        cells = row.find_all(["td", "th"])

        if len(cells) != len(headers):
            continue

        values = [
            normalize(cell.get_text(" ", strip=True))
            for cell in cells
        ]

        session = dict(zip(headers, values))

        if session.get("UNIVERSITÀ"):
            sessions.append(session)

    print(f"Sessions found: {len(sessions)}")

    return sessions


def make_session_id(session):
    identity = "|".join([
        session.get("MODALITÀ", ""),
        session.get("UNIVERSITÀ", ""),
        session.get("CITTÀ", ""),
        session.get("DATA TEST", ""),
        session.get("FINE ISCRIZIONI", "")
    ])

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def is_available(session):
    status = normalize(
        session.get("STATO", "")
    ).upper()

    unavailable_words = [
        "ESAURIT",
        "CHIUS",
        "NON DISPONIBIL"
    ]

    available_words = [
        "DISPONIBIL",
        "APERTO",
        "PRENOT"
    ]

    if any(word in status for word in unavailable_words):
        return False

    if any(word in status for word in available_words):
        return True

    seats = normalize(session.get("POSTI", ""))
    numbers = re.findall(r"\d+", seats)

    if numbers:
        return int(numbers[0]) > 0

    return False


def get_seat_count(session):
    seats = normalize(session.get("POSTI", ""))

    if not seats or seats == "---":
        return None

    numbers = re.findall(r"\d+", seats)

    if numbers:
        return int(numbers[0])

    return None


def check_calendar():
    """
    Fetch calendar and compare it with saved state.
    Returns a report without sending Telegram messages.
    """

    sessions = get_calendar()

    previous_state = load_state()
    current_state = {}
    newly_available = []

    for session in sessions:
        session_id = make_session_id(session)
        available = is_available(session)

        was_available = previous_state.get(
            session_id, False
        )

        current_state[session_id] = available

        if available and not was_available:
            newly_available.append(session)

    return {
        "sessions": sessions,
        "newly_available": newly_available,
        "current_state": current_state
    }


def run_monitor():
    """
    Check CISIA, send notifications for newly available sessions,
    and save the updated state.
    """

    from telegram_sender import send_notification

    result = check_calendar()

    for session in result["newly_available"]:
        send_notification(session)

    save_state(result["current_state"])

    return result
