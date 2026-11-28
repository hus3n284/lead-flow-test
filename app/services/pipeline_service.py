import logging
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Business
from app.processing.dedup import deduplicate
from app.processing.normalizer import normalize
from app.providers.base import LeadSourceProvider
from app.schemas.business import NormalizedBusiness

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    businesses: list[NormalizedBusiness]
    succeeded: list[str] = field(default_factory=list)   # sources that answered
    failed: dict[str, str] = field(default_factory=dict)  # source name -> error


def fetch_and_clean(
    providers: list[LeadSourceProvider], industry: str, location: str
) -> FetchResult:
    """Asks every source, then normalizes and deduplicates the combined results."""
    raw = []
    succeeded: list[str] = []
    failed: dict[str, str] = {}

    for provider in providers:
        try:
            raw.extend(provider.search(industry, location))
            succeeded.append(provider.name)
        except Exception as err:   # one broken source must not break the search
            logger.warning("Source %s failed: %s", provider.name, err)
            failed[provider.name] = str(err)

    cleaned = [normalize(b) for b in raw]
    return FetchResult(deduplicate(cleaned), succeeded, failed)


def save_businesses(db: Session, items: list[NormalizedBusiness]) -> list[Business]:
    """Inserts new businesses and updates ones we already have.

    A business is identified by (source, source_id). A new empty value never
    erases something we already know.
    """
    rows: list[Business] = []
    for item in items:
        data = item.model_dump()
        row = db.scalar(
            select(Business).where(
                Business.source == item.source,
                Business.source_id == item.source_id,
            )
        )
        if row is None:
            row = Business(**data)
            db.add(row)
        else:
            for key, value in data.items():
                if value is not None:
                    setattr(row, key, value)
        rows.append(row)

    db.commit()   # also assigns ids to the new rows
    return rows