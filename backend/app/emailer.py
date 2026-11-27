"""Send an inspection report by email (optional, configured in .env)."""

import smtplib
from email.message import EmailMessage

from .config import CATEGORIES, SMTP_FROM, SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER


def email_enabled() -> bool:
    return bool(SMTP_HOST and SMTP_USER and SMTP_PASSWORD)


def send_report(recipient: str, inspection: dict, pdf_bytes: bytes):
    product = CATEGORIES.get(inspection["category"], inspection["category"])
    message = EmailMessage()
    message["Subject"] = f"VisionGuard {inspection['code']}: {inspection['decision']} ({product})"
    message["From"] = SMTP_FROM
    message["To"] = recipient
    message.set_content(
        f"Inspection {inspection['code']}\n\n"
        f"Product:       {product}\n"
        f"Decision:      {inspection['decision']}\n"
        f"Severity:      {inspection['severity']}\n"
        f"Affected area: {inspection['affected_area']:.2f}%\n\n"
        "The full report is attached.\n"
    )
    message.add_attachment(pdf_bytes, maintype="application", subtype="pdf",
                           filename=f"VisionGuard_{inspection['code']}.pdf")

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        # Log in with AUTH PLAIN only. server.login() would retry other methods after a rejection,
        # and Gmail then drops the connection, hiding the real "wrong password" reason.
        server.user, server.password = SMTP_USER, SMTP_PASSWORD
        try:
            server.auth("PLAIN", server.auth_plain)
        except smtplib.SMTPAuthenticationError as error:
            raise RuntimeError(
                "the mail server rejected SMTP_USER / SMTP_PASSWORD in backend/.env. "
                "For Gmail, use a 16-letter App Password created for that same account."
            ) from error
        server.send_message(message)
