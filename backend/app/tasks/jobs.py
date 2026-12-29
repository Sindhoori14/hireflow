"""Asynchronous background tasks for reminders, email, and analytics refresh."""

from app.db.session import SessionLocal
from app.services.email import send_email
from app.services.reminders import dispatch_upcoming_interview_reminders
from app.tasks.celery_app import celery_app


@celery_app.task(name="hireflow.send_email")
def send_email_task(to_email: str, subject: str, body_text: str) -> bool:
    return send_email(to_email, subject, body_text)


@celery_app.task(name="hireflow.send_interview_reminders")
def send_interview_reminders_task(hours_ahead: int = 24) -> int:
    db = SessionLocal()
    try:
        return dispatch_upcoming_interview_reminders(db, hours_ahead=hours_ahead)
    finally:
        db.close()
