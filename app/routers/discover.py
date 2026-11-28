from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas.business import ScoredBusinessOut
from app.services import discovery_service

router = APIRouter(prefix="/discover", tags=["discover"])


@router.get("", response_model=list[ScoredBusinessOut])
def discover(
    industry: str = Query(min_length=1, max_length=100),
    location: str = Query(min_length=1, max_length=100),
    profile_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return discovery_service.discover(db, user, industry, location, profile_id)