import re
from urllib.parse import urlparse

from app.schemas.business import BusinessDTO, NormalizedBusiness

# Words that don't help tell businesses apart.
# "Hotel Sai Palace" and "Sai Palace Restaurant" both become "sai palace".
NAME_STOP_WORDS = {
    "the", "hotel", "restaurant", "family", "and", "cafe",
    "pvt", "ltd", "private", "limited",
}

# Different spellings of the same category -> one standard value.
CATEGORY_ALIASES = {
    "restaurants": "restaurant", "eatery": "restaurant", "dhaba": "restaurant",
    "food": "restaurant",
    "cafes": "cafe", "café": "cafe", "coffee": "cafe", "coffee shop": "cafe",
    "beauty salon": "salon", "hair salon": "salon", "hairdresser": "salon",
    "beauty parlour": "salon", "parlour": "salon",
}

# Many businesses list a social page as their "website". These domains are
# shared by thousands of businesses, so they must never be used to match duplicates.
SHARED_DOMAINS = {
    "facebook.com", "fb.com", "instagram.com", "linktr.ee", "wa.me",
    "whatsapp.com", "google.com", "goo.gl", "business.site",
    "youtube.com", "twitter.com", "x.com",
}

DOMAIN_PATTERN = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")


def normalize_name(name: str | None) -> str:
    text = (name or "").lower().replace("&", " and ")
    text = re.sub(r"['’`]", "", text)          # Mama's -> mamas
    text = re.sub(r"[^\w\s]|_", " ", text)     # punctuation -> space
    words = text.split()
    kept = [w for w in words if w not in NAME_STOP_WORDS]
    # If every word was a stop word (e.g. "Hotel Restaurant"), keep them all.
    return " ".join(kept or words)


def normalize_phone(phone: str | None) -> str | None:
    """Returns +91XXXXXXXXXX, or None if it doesn't look like a valid number."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone).lstrip("0")   # drop spaces, dashes, leading 0 / 00
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) != 10:
        return None
    return "+91" + digits


def normalize_website_domain(website: str | None) -> str | None:
    """'https://www.Example.com/menu?x=1' -> 'example.com'."""
    if not website:
        return None
    text = website.strip()
    if not text or " " in text:
        return None
    if "://" not in text:
        text = "//" + text
    try:
        host = urlparse(text).hostname
    except ValueError:
        return None
    if not host:
        return None
    host = host.removeprefix("www.")
    if not DOMAIN_PATTERN.match(host):
        return None
    if any(host == d or host.endswith("." + d) for d in SHARED_DOMAINS):
        return None
    return host


def normalize_category(category: str | None) -> str | None:
    if not category or not category.strip():
        return None
    key = category.strip().lower()
    return CATEGORY_ALIASES.get(key, key)


def _clean_text(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def normalize(b: BusinessDTO) -> NormalizedBusiness:
    # Copy only the plain BusinessDTO fields, so this also works on an
    # already-normalized object.
    data = {field: getattr(b, field) for field in BusinessDTO.model_fields}
    data["name"] = _clean_text(b.name) or b.name
    data["category"] = normalize_category(b.category)
    data["address"] = _clean_text(b.address)
    data["city"] = _clean_text(b.city.title() if b.city else None)
    data["phone"] = _clean_text(b.phone)
    data["website"] = _clean_text(b.website)

    return NormalizedBusiness(
        **data,
        normalized_name=normalize_name(b.name),
        normalized_phone=normalize_phone(b.phone),
        website_domain=normalize_website_domain(b.website),
    )