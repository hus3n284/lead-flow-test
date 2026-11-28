from app.core.config import settings
from app.providers.base import LeadSourceProvider
from app.providers.csv_provider import CsvProvider
from app.providers.osm_provider import OsmProvider

# Add new sources here.
AVAILABLE = {
    "csv": CsvProvider,
    "osm": OsmProvider,
}


def get_providers() -> list[LeadSourceProvider]:
    """Returns the sources switched on in ENABLED_PROVIDERS (.env)."""
    names = [n.strip().lower() for n in settings.enabled_providers.split(",")]
    return [AVAILABLE[n]() for n in names if n in AVAILABLE]