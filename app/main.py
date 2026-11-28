from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers the tables)
from app.core.database import Base, engine
from app.routers import analytics, auth, discover, leads, profiles

# Creates missing tables. Alembic will replace this in the database stage.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="LeadFlow Intelligence")

# Development only. We tighten this when FastAPI serves the frontend itself.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix="/api")
api.include_router(auth.router)
api.include_router(profiles.router)
api.include_router(discover.router)
api.include_router(leads.router)
api.include_router(analytics.router)
app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}