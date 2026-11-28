from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import IdealCustomerProfile, User
from app.schemas.profile import ProfileCreate


def list_profiles(db: Session, user: User) -> list[IdealCustomerProfile]:
    stmt = (
        select(IdealCustomerProfile)
        .where(IdealCustomerProfile.user_id == user.id)
        .order_by(IdealCustomerProfile.id)
    )
    return list(db.scalars(stmt))


def create_profile(db: Session, user: User, data: ProfileCreate) -> IdealCustomerProfile:
    profile = IdealCustomerProfile(
        user_id=user.id,
        name=data.name.strip(),
        # exclude_none keeps the stored JSON identical to what the frontend sends
        criteria=[c.model_dump(exclude_none=True) for c in data.criteria],
    )
    db.add(profile)
    db.commit()
    return profile


def get_profile(db: Session, user: User, profile_id: int) -> IdealCustomerProfile:
    """Returns the profile only if it belongs to this user."""
    profile = db.scalar(
        select(IdealCustomerProfile).where(
            IdealCustomerProfile.id == profile_id,
            IdealCustomerProfile.user_id == user.id,
        )
    )
    if profile is None:
        # Same answer for "doesn't exist" and "belongs to someone else".
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
    return profile