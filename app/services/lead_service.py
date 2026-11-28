from collections import Counter

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import Business, Lead, LeadNote, User
from app.schemas.lead import LEAD_STATUSES, NoteCreate
from app.scoring.engine import score_business
from app.services import profile_service


def save_lead(db: Session, user: User, business_id: int, profile_id: int | None = None) -> Lead:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")

    criteria = None
    if profile_id is not None:
        criteria = profile_service.get_profile(db, user, profile_id).criteria
    try:
        score = score_business(business, criteria).score
    except ValueError as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"This profile cannot be used: {err}")

    exists = db.scalar(select(Lead).where(Lead.user_id == user.id,
                                          Lead.business_id == business_id))
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already saved")

    lead = Lead(user_id=user.id, business_id=business_id, score=score)
    db.add(lead)
    try:
        db.commit()
    except IntegrityError:   # two clicks at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Already saved")
    return lead


def list_leads(db: Session, user: User, status_filter: str | None = None,
               min_score: float | None = None, search: str | None = None) -> list[Lead]:
    stmt = (
        select(Lead)
        .join(Business)
        .where(Lead.user_id == user.id)
        .options(selectinload(Lead.notes))
    )
    if status_filter:
        stmt = stmt.where(Lead.status == status_filter.upper())
    if min_score is not None:
        stmt = stmt.where(Lead.score >= min_score)
    if search:
        stmt = stmt.where(Business.name.ilike(f"%{search.strip()}%"))
    stmt = stmt.order_by(Lead.score.desc(), Lead.id)
    return list(db.scalars(stmt))


def get_lead(db: Session, user: User, lead_id: int) -> Lead:
    """Returns the lead only if it belongs to this user."""
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.user_id == user.id))
    if lead is None:
        # Same answer for "doesn't exist" and "belongs to someone else".
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lead not found")
    return lead


def update_status(db: Session, user: User, lead_id: int, new_status: str) -> Lead:
    lead = get_lead(db, user, lead_id)
    lead.status = new_status
    db.commit()
    return lead


def add_note(db: Session, user: User, lead_id: int, data: NoteCreate) -> LeadNote:
    lead = get_lead(db, user, lead_id)
    note = LeadNote(lead_id=lead.id, text=data.text.strip(), follow_up_date=data.follow_up_date)
    db.add(note)
    db.commit()
    return note


def get_stats(db: Session, user: User) -> dict:
    leads = list_leads(db, user)
    by_status = Counter(l.status for l in leads)
    by_category = Counter(l.business.category or "unknown" for l in leads)
    by_city = Counter(l.business.city or "unknown" for l in leads)
    converted = by_status.get("CONVERTED", 0)
    return {
        "total": len(leads),
        "by_status": dict(by_status),
        "by_category": dict(by_category),
        "by_city": dict(by_city),
        "conversion_rate": round(converted / len(leads) * 100) if leads else 0,
    }
