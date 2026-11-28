from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.lead import LeadCreate, LeadOut, NoteCreate, NoteOut, StatusUpdate
from app.services import lead_service

router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
def save_lead(data: LeadCreate, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    return lead_service.save_lead(db, user, data.business_id, data.profile_id)


@router.get("", response_model=list[LeadOut])
def list_leads(
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    minScore: float | None = Query(default=None, ge=0, le=100),  # name matches the frontend
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return lead_service.list_leads(db, user, status_filter, minScore, search)


@router.patch("/{lead_id}/status", response_model=LeadOut)
def update_status(lead_id: int, data: StatusUpdate, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    return lead_service.update_status(db, user, lead_id, data.status)


@router.post("/{lead_id}/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def add_note(lead_id: int, data: NoteCreate, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    return lead_service.add_note(db, user, lead_id, data)
