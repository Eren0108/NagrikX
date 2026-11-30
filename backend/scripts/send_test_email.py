import os
import sys
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")

from services.mailer import deliver_email, get_smtp_config, safe_error  # noqa: E402


def main() -> int:
    recipient = os.getenv("TEST_RECIPIENT", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()

    if not recipient:
        print("ValueError: TEST_RECIPIENT is not configured in backend/.env")
        return 1

    try:
        host, port, smtp_user, smtp_pass = get_smtp_config()
        msg = EmailMessage()
        msg["Subject"] = "[NagrikX] SMTP Diagnostic Test"
        msg["From"] = smtp_user
        msg["To"] = recipient
        msg.set_content("NagrikX test email from backend/scripts/send_test_email.py.")

        deliver_email(msg)
        print(f"SUCCESS: sent to {recipient} via {host}:{port}")
        return 0
    except Exception as exc:
        print(safe_error(exc, smtp_pass))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
