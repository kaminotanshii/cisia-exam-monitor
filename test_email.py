from email_sender import send_notification


test_session = {
    "UNIVERSITÀ": "TEST UNIVERSITY",
    "CITTÀ": "TEST CITY",
    "MODALITÀ": "CENT@UNI",
    "DATA TEST": "01/12/2026",
    "FINE ISCRIZIONI": "30/11/2026",
    "POSTI": "5",
    "STATO": "DISPONIBILE"
}


print("Starting Gmail test...")

send_notification(test_session)

print("Gmail test completed successfully.")
