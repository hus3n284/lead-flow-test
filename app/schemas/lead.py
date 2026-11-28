from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.business import BusinessOut

LEAD_STATUSES = ["NEW", "CONTACTED", "INTERESTED", "CONVERTED", "LOST"]


class LeadCreate(BaseModel):
    business_id: int
    profile_id: int | None = None   # score with this profile (default scoring if omitted)


class StatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        v = v.upper()
        if v not in LEAD_STATUSES:
            raise ValueError(f"Status must be one of {LEAD_STATUSES}")
        return v


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    follow_up_date: date | None = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    follow_up_date: date | None = None


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    score: float | None = None
    business: BusinessOut
    notes: list[NoteOut] = []