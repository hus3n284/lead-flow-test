from typing import Protocol

from app.schemas.business import BusinessDTO


class LeadSourceProvider(Protocol):
    """Every data source must follow this shape.

    To add a new source, write a class with a `name` and a `search` method,
    then add it to registry.py. Nothing else in the project changes.
    """

    name: str

    def search(self, industry: str, location: str) -> list[BusinessDTO]:
        ...