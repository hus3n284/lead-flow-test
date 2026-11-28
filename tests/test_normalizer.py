import pytest

from app.processing.normalizer import (
    normalize, normalize_category, normalize_name,
    normalize_phone, normalize_website_domain,
)
from app.schemas.business import BusinessDTO


@pytest.mark.parametrize("raw, expected", [
    ("Hotel Sai Palace", "sai palace"),
    ("Sai Palace Restaurant", "sai palace"),
    ("The Coffee Corner", "coffee corner"),
    ("Mama's Kitchen", "mamas kitchen"),
    ("Tadka Dhaba & Restaurant", "tadka dhaba"),
    ("Beans & Bites", "beans bites"),
    ("Hotel Restaurant", "hotel restaurant"),   # all stop words: keep them
])
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("+919800000001", "+919800000001"),
    ("98000 00001", "+919800000001"),
    ("0 98000 00003", "+919800000003"),
    ("098000-00006", "+919800000006"),
    ("+91 98000 00001", "+919800000001"),
    ("0253-2345678", "+912532345678"),
    ("12345", None),
    ("", None),
    (None, None),
])
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("https://www.urbanbites.in/", "urbanbites.in"),
    ("www.grandthali.com", "grandthali.com"),
    ("PANCHAVATI.com/menu?x=1", "panchavati.com"),
    ("http://coffeecorner.in:8080/", "coffeecorner.in"),
    ("https://facebook.com/somecafe", None),     # shared domain, never match on it
    ("https://m.facebook.com/somecafe", None),
    ("notawebsite", None),
    ("", None),
    (None, None),
])
def test_normalize_website_domain(raw, expected):
    assert normalize_website_domain(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("Dhaba", "restaurant"),
    ("Coffee Shop", "cafe"),
    ("  Salon ", "salon"),
    ("pharmacy", "pharmacy"),
    (None, None),
    ("   ", None),
])
def test_normalize_category(raw, expected):
    assert normalize_category(raw) == expected


def test_normalize_whole_record():
    dto = BusinessDTO(
        name="  Hotel   Sai Palace ", city="nashik", phone="98000 00001",
        website="https://www.saipalace.in/", category="Restaurants",
        source="TEST", source_id="1",
    )
    n = normalize(dto)
    assert n.name == "Hotel Sai Palace"
    assert n.city == "Nashik"
    assert n.category == "restaurant"
    assert n.normalized_name == "sai palace"
    assert n.normalized_phone == "+919800000001"
    assert n.website_domain == "saipalace.in"


def test_normalize_is_repeatable():
    n = normalize(BusinessDTO(name="Hotel A", source="T", source_id="1"))
    assert normalize(n) == n