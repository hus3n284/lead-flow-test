from rapidfuzz import fuzz

from app.processing.geo import distance_m
from app.processing.normalizer import normalize
from app.schemas.business import BusinessDTO, NormalizedBusiness

NAME_THRESHOLD = 85          # name similarity (0-100) needed when coordinates exist
NO_COORDS_THRESHOLD = 92     # stricter when we can't check the distance
MAX_DISTANCE_M = 150         # "same place" if closer than this


def name_similarity(a: NormalizedBusiness, b: NormalizedBusiness) -> float:
    if not a.normalized_name or not b.normalized_name:
        return 0.0
    return fuzz.token_sort_ratio(a.normalized_name, b.normalized_name)


def is_duplicate(a: NormalizedBusiness, b: NormalizedBusiness) -> bool:
    """Checks from the strongest evidence to the weakest."""
    # 1. Literally the same record from the same source.
    if a.source == b.source and a.source_id == b.source_id:
        return True

    # 2. Same phone number.
    if a.normalized_phone and a.normalized_phone == b.normalized_phone:
        return True

    # 3. Same website domain.
    if a.website_domain and a.website_domain == b.website_domain:
        return True

    # 4. Very similar name AND at the same place.
    similarity = name_similarity(a, b)
    dist = distance_m(a.lat, a.lng, b.lat, b.lng)
    if dist is not None:
        return similarity >= NAME_THRESHOLD and dist <= MAX_DISTANCE_M

    # No coordinates: fall back to the same city plus a stricter name match.
    same_city = bool(a.city and b.city and a.city.lower() == b.city.lower())
    return same_city and similarity >= NO_COORDS_THRESHOLD


def group_duplicates(items: list[NormalizedBusiness]) -> list[list[NormalizedBusiness]]:
    """Clusters records that are duplicates of each other (directly or through a chain)."""
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if is_duplicate(items[i], items[j]):
                parent[find(j)] = find(i)

    groups: dict[int, list[NormalizedBusiness]] = {}
    for index, item in enumerate(items):
        groups.setdefault(find(index), []).append(item)
    return list(groups.values())


def _filled(b: NormalizedBusiness) -> int:
    return sum(getattr(b, f) is not None for f in BusinessDTO.model_fields)


def merge_group(group: list[NormalizedBusiness]) -> NormalizedBusiness:
    """Merges duplicates into one record.

    The most complete record (then the one with more reviews) is kept as the base,
    and any empty field is filled from the others. Nothing is thrown away.
    """
    primary = max(group, key=lambda b: (_filled(b), b.review_count or 0))
    merged = {f: getattr(primary, f) for f in BusinessDTO.model_fields}

    for other in group:
        if other is primary:
            continue
        for field in merged:
            if merged[field] is None and getattr(other, field) is not None:
                merged[field] = getattr(other, field)

    return normalize(BusinessDTO(**merged))   # re-clean, since fields may have been filled


def deduplicate(items: list[NormalizedBusiness]) -> list[NormalizedBusiness]:
    return [merge_group(group) for group in group_duplicates(items)]