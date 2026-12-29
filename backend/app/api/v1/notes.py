"""Internal recruiter and hiring-manager collaboration notes."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, InternalNote, User

router = APIRouter(prefix="/applications/{application_id}/notes", tags=["notes"])


class NoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    is_private: bool = False


@router.get("")
def list_notes(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    if current_user.role == "candidate":
        raise ForbiddenError("Candidates cannot view internal notes")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)
    notes = (
        db.query(InternalNote)
        .filter(InternalNote.application_id == app_record.id)
        .order_by(InternalNote.created_at.desc())
        .all()
    )
    return [
        {
            "id": n.id,
            "author_id": n.author_id,
            "content": n.content,
            "is_private": n.is_private,
            "created_at": n.created_at.isoformat(),
        }
        for n in notes
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_note(
    application_id: str,
    payload: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if current_user.role == "candidate":
        raise ForbiddenError("Candidates cannot create internal notes")
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    verify_org_membership(app_record.organization_id, current_user, db)
    note = InternalNote(
        organization_id=app_record.organization_id,
        application_id=app_record.id,
        author_id=current_user.id,
        content=payload.content.strip(),
        is_private=payload.is_private,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "content": note.content, "is_private": note.is_private}
