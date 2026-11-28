import pytest

from app.processing.dedup import deduplicate, group_duplicates, is_duplicate, merge_group
from app.processing.geo import distance_m
from app.processing.normalizer import normalize
from app.providers.csv_provider import CsvProvider
from app.schemas.business import BusinessDTO


def make(name, **kwargs):
    kwargs.setdefault("source", "TEST")
    kwargs.setdefault("source_id", name)
    return normalize(BusinessDTO(name=name, **kwargs))


@pytest.fixture(scope="module")
def nashik():
    """All 37 Nashik rows of the sample CSV, normalized, keyed by source_id."""
    items = [normalize(b) for b in CsvProvider().search("", "Nashik")]
    return {b.source_id: b for b in items}


# ---------- geo ----------

def test_distance_same_point_is_zero():
    assert distance_m(19.9975, 73.7790, 19.9975, 73.7790) == pytest.approx(0, abs=0.01)


def test_distance_one_degree_of_latitude():
    assert distance_m(0, 0, 1, 0) == pytest.approx(111_195, abs=100)


def test_distance_missing_coordinates():
    assert distance_m(None, 73.7, 19.9, 73.7) is None


# ---------- is_duplicate ----------

@pytest.mark.parametrize("a, b", [
    ("C001", "C002"),   # same phone, different spelling of the name
    ("C004", "C005"),   # same phone, messy format
    ("C006", "C007"),   # no phone on one side: name + distance decide
    ("C008", "C009"),   # misspelled name, same phone
    ("C029", "C030"),   # same phone and same website domain
])
def test_known_duplicates(nashik, a, b):
    assert is_duplicate(nashik[a], nashik[b])


@pytest.mark.parametrize("a, b", [
    ("C001", "C021"),   # both start with "Sai" but are different businesses
    ("C003", "C026"),   # both in Panchavati, different names
    ("C010", "C015"),
    ("C029", "C031"),   # two different cafes
    ("C014", "C006"),   # both "dhaba" but far apart
])
def test_known_non_duplicates(nashik, a, b):
    assert not is_duplicate(nashik[a], nashik[b])


def test_same_name_far_apart_is_not_duplicate():
    a = make("Spice Garden", lat=19.99, lng=73.78, city="Nashik")
    b = make("Spice Garden", lat=18.52, lng=73.85, city="Pune", source_id="x")
    assert not is_duplicate(a, b)


def test_no_coordinates_needs_same_city():
    a = make("Spice Garden", city="Nashik")
    same_city = make("Spice Garden", city="Nashik", source_id="x")
    other_city = make("Spice Garden", city="Pune", source_id="y")
    assert is_duplicate(a, same_city)
    assert not is_duplicate(a, other_city)


def test_social_media_site_does_not_match():
    a = make("Alpha Cafe Nashik", website="https://facebook.com/alpha", city="A")
    b = make("Omega Bakery", website="https://facebook.com/omega", city="B")
    assert not is_duplicate(a, b)


# ---------- grouping and merging ----------

def test_sample_csv_groups(nashik):
    groups = group_duplicates(list(nashik.values()))
    assert len(nashik) == 37
    assert len(groups) == 32                          # 37 rows - 5 duplicates
    assert sorted(len(g) for g in groups if len(g) > 1) == [2, 2, 2, 2, 2]


def test_deduplicate_returns_one_record_per_group(nashik):
    assert len(deduplicate(list(nashik.values()))) == 32


def test_merge_keeps_most_complete_record(nashik):
    merged = merge_group([nashik["C001"], nashik["C002"]])
    assert merged.name == "Sai Palace Restaurant"     # more reviews, so it is the base
    assert merged.review_count == 120


def test_merge_fills_missing_fields():
    a = make("Blue Door Cafe", phone="9800000099", lat=19.99, lng=73.78, rating=4.0, review_count=10)
    b = make("Blue Door", phone="98000 00099", website="https://bluedoor.in", source_id="b")
    merged = merge_group([a, b])
    assert merged.website == "https://bluedoor.in"    # filled from b
    assert merged.website_domain == "bluedoor.in"     # derived fields refreshed
    assert merged.rating == 4.0                       # kept from a