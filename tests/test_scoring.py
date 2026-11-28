import pytest

from app.processing.normalizer import normalize
from app.providers.csv_provider import CsvProvider
from app.schemas.business import BusinessDTO
from app.scoring.engine import DEFAULT_CRITERIA, score_business
from app.scoring.rules import RULES

# Same profile as the sample one in the frontend.
PROFILE = [
    {"rule": "no_website", "weight": 40},
    {"rule": "rating_range", "weight": 20, "min": 3.0, "max": 4.5},
    {"rule": "min_reviews", "weight": 15, "value": 50},
    {"rule": "category_match", "weight": 25, "value": "restaurant"},
]


def make(**kwargs):
    kwargs.setdefault("name", "Test Place")
    kwargs.setdefault("source", "TEST")
    kwargs.setdefault("source_id", "1")
    return normalize(BusinessDTO(**kwargs))


# ---------- individual rules ----------

def test_no_website_rule():
    rule = RULES["no_website"]
    assert rule.evaluate(make(), {}).value == 1.0
    assert rule.evaluate(make(website="https://shop.in"), {}).value == 0.0


def test_social_media_page_counts_as_no_website():
    result = RULES["no_website"].evaluate(make(website="https://facebook.com/x"), {})
    assert result.value == 1.0
    assert "social" in result.reason.lower()


@pytest.mark.parametrize("rating, expected", [
    (3.0, 1.0), (4.5, 1.0), (4.1, 1.0),   # both ends are included
    (2.9, 0.0), (4.6, 0.0), (None, 0.0),
])
def test_rating_range_rule(rating, expected):
    params = {"min": 3.0, "max": 4.5}
    assert RULES["rating_range"].evaluate(make(rating=rating), params).value == expected


@pytest.mark.parametrize("count, expected", [(50, 1.0), (49, 0.0), (500, 1.0), (None, 0.0)])
def test_min_reviews_rule(count, expected):
    assert RULES["min_reviews"].evaluate(make(review_count=count), {"value": 50}).value == expected


def test_category_match_rule_understands_aliases():
    rule = RULES["category_match"]
    assert rule.evaluate(make(category="Dhaba"), {"value": "restaurant"}).value == 1.0
    assert rule.evaluate(make(category="restaurant"), {"value": "Restaurants"}).value == 1.0
    assert rule.evaluate(make(category="cafe"), {"value": "restaurant"}).value == 0.0
    assert rule.evaluate(make(), {"value": "restaurant"}).value == 0.0   # unknown category


def test_rule_with_missing_params_raises():
    with pytest.raises(ValueError):
        RULES["rating_range"].evaluate(make(rating=4.0), {})
    with pytest.raises(ValueError):
        RULES["category_match"].evaluate(make(), {})


# ---------- the engine ----------

def test_perfect_match_scores_100():
    b = make(category="restaurant", rating=4.1, review_count=120)
    assert score_business(b, PROFILE).score == 100.0


def test_partial_match():
    # Has a website (loses 40), everything else matches: 20 + 15 + 25 = 60
    b = make(category="restaurant", rating=4.3, review_count=340, website="https://a.in")
    assert score_business(b, PROFILE).score == 60.0


def test_nothing_matches_scores_zero():
    b = make(category="salon", rating=2.0, review_count=1, website="https://a.in")
    assert score_business(b, PROFILE).score == 0.0


def test_weights_are_relative():
    b = make(rating=4.0)   # no website, rating ok
    small = [{"rule": "no_website", "weight": 4}, {"rule": "min_reviews", "weight": 1, "value": 50}]
    large = [{"rule": "no_website", "weight": 40}, {"rule": "min_reviews", "weight": 10, "value": 50}]
    assert score_business(b, small).score == score_business(b, large).score == 80.0


def test_default_criteria_used_when_none_given():
    b = make(rating=4.1, review_count=120)
    assert score_business(b).score == 100.0
    assert score_business(b, None).score == score_business(b, DEFAULT_CRITERIA).score


def test_empty_criteria_scores_zero():
    assert score_business(make(), []).score == 0.0


def test_unknown_rule_raises():
    with pytest.raises(ValueError):
        score_business(make(), [{"rule": "made_up", "weight": 10}])


def test_breakdown_explains_the_score():
    b = make(category="restaurant", rating=4.3, review_count=340, website="https://a.in")
    result = score_business(b, PROFILE)
    assert [item["rule"] for item in result.breakdown] == [
        "no_website", "rating_range", "min_reviews", "category_match"]
    assert sum(item["points"] for item in result.breakdown) == pytest.approx(result.score, abs=0.1)
    assert result.breakdown[0]["points"] == 0.0 and "website" in result.breakdown[0]["reason"].lower()


def test_ranking_on_sample_data():
    items = {b.source_id: normalize(b) for b in CsvProvider().search("restaurant", "Nashik")}
    # No website, rating 4.1, 120 reviews, restaurant -> perfect
    assert score_business(items["C001"], PROFILE).score == 100.0
    # Website, rating 4.6 (too high): only reviews (15) + category (25) match
    assert score_business(items["C024"], PROFILE).score == 40.0
    assert score_business(items["C001"], PROFILE).score > score_business(items["C010"], PROFILE).score