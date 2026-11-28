from dataclasses import dataclass, field
from typing import Any

from app.scoring.rules import RULES

# Used when the user picks "No profile (default scoring)".
DEFAULT_CRITERIA: list[dict] = [
    {"rule": "no_website", "weight": 40},
    {"rule": "rating_range", "weight": 20, "min": 3.0, "max": 4.5},
    {"rule": "min_reviews", "weight": 15, "value": 50},
]


@dataclass
class ScoreResult:
    score: float                       # 0-100
    breakdown: list[dict] = field(default_factory=list)


def score_business(business: Any, criteria: list[dict] | None = None) -> ScoreResult:
    """Scores one business against a profile's criteria.

    criteria: list of dicts like {"rule": "no_website", "weight": 40}.
    None means the default criteria. An empty list scores 0.
    """
    if criteria is None:
        criteria = DEFAULT_CRITERIA

    evaluated = []
    for item in criteria:
        rule = RULES.get(item.get("rule"))
        if rule is None:
            raise ValueError(f"Unknown scoring rule: {item.get('rule')!r}")
        weight = float(item.get("weight", 0))
        if weight <= 0:
            continue
        evaluated.append((rule, weight, rule.evaluate(business, item)))

    total_weight = sum(weight for _, weight, _ in evaluated)
    if total_weight == 0:
        return ScoreResult(score=0.0)

    breakdown = []
    earned = 0.0
    for rule, weight, result in evaluated:
        points = weight * result.value * 100 / total_weight
        earned += points
        breakdown.append({
            "rule": rule.key,
            "label": rule.label,
            "weight": weight,
            "matched": result.value,
            "points": round(points, 1),
            "reason": result.reason,
        })

    return ScoreResult(score=round(earned, 1), breakdown=breakdown)