import re

import httpx

from app.schemas.business import BusinessDTO

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
MAX_RESULTS = 100

# What the user types  ->  the OpenStreetMap tag that means it.
INDUSTRY_TAGS = {
    "restaurant": ("amenity", "restaurant"),
    "cafe": ("amenity", "cafe"),
    "bar": ("amenity", "bar"),
    "fast food": ("amenity", "fast_food"),
    "pharmacy": ("amenity", "pharmacy"),
    "school": ("amenity", "school"),
    "hotel": ("tourism", "hotel"),
    "salon": ("shop", "hairdresser"),
    "gym": ("leisure", "fitness_centre"),
}


def _safe(text: str) -> str:
    """Keep only characters that are safe inside an Overpass query string."""
    return re.sub(r"[^\w\s\-.']", "", text).strip()


def _build_query(tag: tuple[str, str], location: str) -> str:
    key, value = tag
    return (
        "[out:json][timeout:25];\n"
        f'area["name"="{location}"]["boundary"="administrative"]->.a;\n'
        f'nwr["{key}"="{value}"]["name"](area.a);\n'
        f"out center tags {MAX_RESULTS};"
    )


def _address(tags: dict) -> str | None:
    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb"),
    ]
    text = ", ".join(p for p in parts if p)
    return text or None


class OsmProvider:
    """Fetches real businesses from OpenStreetMap (needs internet).

    OpenStreetMap has no ratings or review counts, so those stay empty.
    Network problems raise httpx errors; the discovery service catches them
    so one failing source never breaks the whole search.
    """

    name = "OSM"

    def search(self, industry: str, location: str) -> list[BusinessDTO]:
        tag = INDUSTRY_TAGS.get(industry.strip().lower())
        place = _safe(location)
        if tag is None or not place:
            return []  # industry we don't know how to ask OSM about

        response = None
        last_error: Exception | None = None
        for url in OVERPASS_URLS:
            try:
                response = httpx.post(
                    url,
                    data={"data": _build_query(tag, place)},
                    headers={"User-Agent": "LeadFlow-College-Project/1.0"},
                    timeout=30,
                )
                response.raise_for_status()
                break  # this server worked
            except httpx.HTTPError as err:
                last_error = err
                response = None
        if response is None:
            raise last_error  # every server failed

        results: list[BusinessDTO] = []
        for element in response.json().get("elements", []):
            tags = element.get("tags", {})
            name = tags.get("name")
            if not name:
                continue

            # Nodes have lat/lon directly; ways and relations have a "center".
            center = element.get("center", {})
            lat = element.get("lat", center.get("lat"))
            lng = element.get("lon", center.get("lon"))

            results.append(
                BusinessDTO(
                    name=name,
                    category=industry.strip().lower(),
                    address=_address(tags),
                    city=tags.get("addr:city") or location.strip().title(),
                    phone=tags.get("phone") or tags.get("contact:phone"),
                    website=tags.get("website") or tags.get("contact:website"),
                    lat=lat,
                    lng=lng,
                    source=self.name,
                    source_id=f"{element['type']}/{element['id']}",
                )
            )
        return results