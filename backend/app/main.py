from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.api import auth, contracts, clauses, analysis, review, export
from app.core.database import engine, Base

# Create tables (alembic handles migrations, but this is a fallback)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Contract Clause Extraction & Risk Analysis Platform",
    description="AI-powered contract analysis with clause extraction, risk scoring, and gap analysis.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploads
upload_dir = os.getenv("UPLOAD_DIR", "/app/uploads")
os.makedirs(upload_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=upload_dir), name="uploads")

# Routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(contracts.router, prefix="/api/contracts", tags=["Contracts"])
app.include_router(clauses.router, prefix="/api/clauses", tags=["Clauses"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])
app.include_router(review.router, prefix="/api/review", tags=["Review"])
app.include_router(export.router, prefix="/api/export", tags=["Export"])


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "Finance Contract Platform"}
