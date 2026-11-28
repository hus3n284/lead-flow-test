from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# The rule keys the scoring engine will support (same as the frontend).
VALID_RULES = {"no_website", "rating_range", "min_reviews", "category_match"}


class CriterionIn(BaseModel):
    rule: str
    weight: float = Field(gt=0, le=100)
    min: float | None = None
    max: float | None = None
    value: float | str | None = None

    @field_validator("rule")
    @classmethod
    def known_rule(cls, v: str) -> str:
        if v not in VALID_RULES:
            raise ValueError(f"Unknown rule '{v}'")
        return v

    @model_validator(mode="after")
    def required_params(self):
        if self.rule == "rating_range":
            if self.min is None or self.max is None:
                raise ValueError("rating_range needs min and max")
            if self.min > self.max:
                raise ValueError("rating_range min cannot be above max")
        if self.rule in ("min_reviews", "category_match") and self.value in (None, ""):
            raise ValueError(f"{self.rule} needs a value")
        return self


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    criteria: list[CriterionIn] = Field(min_length=1)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    criteria: list[dict]