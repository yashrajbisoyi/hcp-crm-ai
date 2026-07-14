from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app import models  # noqa: F401  (ensure models are registered before create_all)
from app.routers import chat, interactions

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First HCP CRM API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(interactions.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def seed_demo_data():
    """Seed a couple of demo HCPs so `search_hcp` has something to find."""
    from app.database import SessionLocal
    from app.models import HCP

    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            db.add_all([
                HCP(name="Dr. Smith", specialty="Cardiology", institution="City General Hospital"),
                HCP(name="Dr. John", specialty="Oncology", institution="St. Mary's Medical Center"),
                HCP(name="Dr. Priya Rao", specialty="Endocrinology", institution="Apollo Clinic"),
            ])
            db.commit()
    finally:
        db.close()
