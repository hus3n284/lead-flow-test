from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import SearchJob, User
from app.providers.registry import get_providers
from app.schemas.business import BusinessOut, ScoredBusinessOut
from app.scoring.engine import score_business
from app.services import pipeline_service, profile_service


def discover(
    db: Session,
    user: User,
    industry: str,
    location: str,
    profile_id: int | None = None,
) -> list[ScoredBusinessOut]:
    industry, location = industry.strip(), location.strip()
    if not industry or not location:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Industry and location are required")

    # None means the default scoring criteria.
    criteria = None
    if profile_id is not None:
        criteria = profile_service.get_profile(db, user, profile_id).criteria

    providers = get_providers()
    if not providers:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "No data sources are enabled")

    fetched = pipeline_service.fetch_and_clean(providers, industry, location)

    job = SearchJob(user_id=user.id, industry=industry, location=location)
    if not fetched.succeeded:
        job.status = "FAILED"
        db.add(job)
        db.commit()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "All data sources failed. Please try again in a moment.")

    rows = pipeline_service.save_businesses(db, fetched.businesses)

    try:
        scored = [(row, score_business(row, criteria)) for row in rows]
    except ValueError as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"This profile cannot be used: {err}")

    # Best leads first; equal scores sorted by name so the order is stable.
    scored.sort(key=lambda pair: (-pair[1].score, pair[0].name.lower()))

    job.status = "COMPLETED"
    job.result_count = len(rows)
    db.add(job)
    db.commit()

    return [
        ScoredBusinessOut(
            **BusinessOut.model_validate(row).model_dump(),
            score=result.score,
            breakdown=result.breakdown,
        )
        for row, result in scored
    ]