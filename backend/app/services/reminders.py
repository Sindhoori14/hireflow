"""Interview reminder finder and notification dispatcher."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import Application, CandidateProfile, Interview, Notification, User
from app.services.email import send_email


def dispatch_upcoming_interview_reminders(db: Session, hours_ahead: int = 24) -> int:
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(hours=hours_ahead)
    upcoming = (
        db.query(Interview)
        .filter(
            Interview.status == "scheduled",
            Interview.reminder_sent.is_(False),
            Interview.scheduled_at >= now,
            Interview.scheduled_at <= cutoff,
        )
        .all()
    )
    sent = 0
    for iv in upcoming:
        app_record = db.query(Application).filter(Application.id == iv.application_id).first()
        if not app_record:
            continue
        profile = db.query(CandidateProfile).filter(CandidateProfile.id == app_record.candidate_profile_id).first()
        user = db.query(User).filter(User.id == profile.user_id).first() if profile else None
        if user:
            subject = f"Reminder: {iv.title} scheduled soon"
            message = f"Your interview '{iv.title}' is scheduled for {iv.scheduled_at.isoformat()}."
            send_email(user.email, subject, message)
            db.add(
                Notification(
                    user_id=user.id,
                    organization_id=iv.organization_id,
                    event_type="interview_reminder",
                    title=subject,
                    message=message,
                )
            )
            iv.reminder_sent = True
            sent += 1
    if sent:
        db.commit()
    return sent
