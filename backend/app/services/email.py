"""Email notification service supporting console (dev) and SMTP backends."""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("hireflow.email")


def send_email(to_email: str, subject: str, body_text: str) -> bool:
    if settings.email_backend == "console":
        logger.info(
            "email_dispatched_console",
            extra={"extra_fields": {"to": to_email, "subject": subject}},
        )
        return True

    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body_text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_username and settings.smtp_password:
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(msg)
    return True
