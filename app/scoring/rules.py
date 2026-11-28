from dataclasses import dataclass
from typing import Any, Protocol

from app.processing.normalizer import normalize_category


@dataclass(frozen=True)
class RuleResult:
    value: float   # 0.0 (no match) to 1.0 (full match)
    reason: str    # shown to the user as "why this score"


class ScoringRule(Protocol):
    """To add a rule: write a class like these and add it to RULES below."""
    key: str
    label: str

    def evaluate(self, business: Any, params: dict) -> RuleResult:
        ...


def _number(params: dict, name: str) -> float:
    try:
        return float(params[name])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"Rule is missing a valid '{name}' value")


class NoWebsiteRule:
    key = "no_website"
    label = "No website"

    def evaluate(self, business, params):
        # Prefer the cleaned domain: social media pages are cleaned to None.
        if hasattr(business, "website_domain"):
            has_site = bool(business.website_domain)
        else:
            has_site = bool(getattr(business, "website", None))

        if has_site:
            return RuleResult(0.0, "Has a website")
        if getattr(business, "website", None):
            return RuleResult(1.0, "Only a social media or invalid link, no real website")
        return RuleResult(1.0, "No website listed")


class RatingRangeRule:
    key = "rating_range"
    label = "Rating in range"

    def evaluate(self, business, params):
        low, high = _number(params, "min"), _number(params, "max")
        rating = getattr(business, "rating", None)
        if rating is None:
            return RuleResult(0.0, "No rating available")
        if low <= rating <= high:
            return RuleResult(1.0, f"Rating {rating} is within {low}-{high}")
        return RuleResult(0.0, f"Rating {rating} is outside {low}-{high}")


class MinReviewsRule:
    key = "min_reviews"
    label = "Enough reviews"

    def evaluate(self, business, params):
        minimum = _number(params, "value")
        count = getattr(business, "review_count", None)
        if count is None:
            return RuleResult(0.0, "No review count available")
        if count >= minimum:
            return RuleResult(1.0, f"{count} reviews (needs {minimum:g}+)")
        return RuleResult(0.0, f"Only {count} reviews (needs {minimum:g}+)")


class CategoryMatchRule:
    key = "category_match"
    label = "Category match"

    def evaluate(self, business, params):
        wanted = normalize_category(str(params.get("value") or ""))
        if not wanted:
            raise ValueError("Rule is missing a category value")
        actual = normalize_category(getattr(business, "category", None))
        if actual == wanted:
            return RuleResult(1.0, f"Category is {actual}")
        return RuleResult(0.0, f"Category is {actual or 'unknown'}, not {wanted}")


RULES: dict[str, ScoringRule] = {
    rule.key: rule
    for rule in (NoWebsiteRule(), RatingRangeRule(), MinReviewsRule(), CategoryMatchRule())
}