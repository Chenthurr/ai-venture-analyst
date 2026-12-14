from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import get_db
from app.routers import auth, projects, documents, financials, analysis, reports, dashboard


app = FastAPI(
    title="AI Venture Analyst API",
    description="AI-powered startup investment analysis platform.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(financials.router)
app.include_router(analysis.router)
app.include_router(reports.router)
app.include_router(dashboard.router)


@app.get("/api/health/live")
def liveness():
    return {"status": "ok"}


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    """Readiness check: only report ready when the database is reachable."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status": "ok", "database": "connected", "openai_configured": bool(settings.openai_api_key)}
