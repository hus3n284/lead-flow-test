from pydantic import BaseModel, ConfigDict


class BusinessDTO(BaseModel):
    """The common format every data source (CSV, OSM, ...) must return."""
    name: str
    category: str | None = None
    address: str | None = None
    city: str | None = None
    phone: str | None = None
    website: str | None = None
    lat: float | None = None
    lng: float | None = None
    rating: float | None = None
    review_count: int | None = None
    source: str
    source_id: str


class BusinessOut(BaseModel):
    """A business as sent to the frontend. Matches the mock data fields."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str | None = None
    address: str | None = None
    city: str | None = None
    phone: str | None = None
    website: str | None = None
    rating: float | None = None
    review_count: int | None = None
    source: str


class ScoredBusinessOut(BusinessOut):
    """Discovery result: a business plus its score and the reasons for it."""
    score: float
    breakdown: list[dict] = []
    
    
class NormalizedBusiness(BusinessDTO):
    """A BusinessDTO plus the cleaned fields used for duplicate matching."""
    normalized_name: str
    normalized_phone: str | None = None
    website_domain: str | None = None