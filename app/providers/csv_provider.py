import csv
from pathlib import Path

from app.schemas.business import BusinessDTO

# <project root>/data/sample_businesses.csv
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "sample_businesses.csv"


def _clean(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def _to_float(value: str | None) -> float | None:
    try:
        return float(value) if value and value.strip() else None
    except ValueError:
        return None


def _to_int(value: str | None) -> int | None:
    number = _to_float(value)
    return int(number) if number is not None else None


class CsvProvider:
    """Reads businesses from a local CSV file. Works offline."""

    name = "CSV"

    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = path

    def search(self, industry: str, location: str) -> list[BusinessDTO]:
        industry = industry.strip().lower()
        location = location.strip().lower()
        results: list[BusinessDTO] = []

        if not self.path.exists():
            return results

        # utf-8-sig also handles files saved by Excel
        with open(self.path, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                name = _clean(row.get("name"))
                source_id = _clean(row.get("source_id"))
                if not name or not source_id:
                    continue  # skip broken rows

                category = (_clean(row.get("category")) or "").lower()
                city = (_clean(row.get("city")) or "").lower()
                if industry not in category or city != location:
                    continue

                results.append(
                    BusinessDTO(
                        name=name,
                        category=category or None,
                        address=_clean(row.get("address")),
                        city=_clean(row.get("city")),
                        phone=_clean(row.get("phone")),
                        website=_clean(row.get("website")),
                        lat=_to_float(row.get("lat")),
                        lng=_to_float(row.get("lng")),
                        rating=_to_float(row.get("rating")),
                        review_count=_to_int(row.get("review_count")),
                        source=self.name,
                        source_id=source_id,
                    )
                )
        return results