# Importing the entities registers every table with SQLAlchemy.
from app.models.entities import (  # noqa: F401
    Business,
    IdealCustomerProfile,
    Lead,
    LeadNote,
    SearchJob,
    User,
)