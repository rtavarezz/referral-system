from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import referral
from app.database import engine, Base
import os

# Create database tables only if not in test mode.
if os.getenv("TESTING") != "1":
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Referral Commission System",
    description="3-level referral system with commission tracking and distribution",
    version="1.0.0"
)

# CORS middleware for frontend access.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers.
app.include_router(referral.router)


@app.get("/")
def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Referral Commission System API"}


@app.get("/health")
def health():
    """Detailed health check."""
    return {"status": "healthy", "database": "connected"}
