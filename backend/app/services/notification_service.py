"""Persistent notification creation with unread duplicate suppression."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Notification


def create_notification_once(
    db: Session,
    *,
    user_id: str,
    event_type: str,
    title: str,
    message: str,
    organization_id: str | None = None,
) -> Notification:
    """Create a notification unless an identical unread one already exists."""
    existing = (
        db.query(Notification)
        .filter(
            Notification.user_id == user_id,
            Notification.event_type == event_type,
            Notification.title == title,
            Notification.message == message,
            Notification.is_read.is_(False),
        )
        .first()
    )
    if existing:
        return existing

    note = Notification(
        user_id=user_id,
        organization_id=organization_id,
        event_type=event_type,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(note)
    db.flush()
    return note
