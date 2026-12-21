"""Main FastAPI application entry point for Apex Smart Bank."""

from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.config import APP_NAME, APP_ENV
from backend.database import check_db_connection
# [NEW] Import the transactions router alongside accounts and customers
from backend.routers import accounts, customers, transactions

app = FastAPI(
    title=APP_NAME,
    version="1.0.0",
    description="Smart Banking AI Core Backend with PostgreSQL"
)

# Enable CORS so the browser frontend can call backend APIs
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(customers.router)
app.include_router(accounts.router)
# [NEW] Attach the transactions router to the main FastAPI server
app.include_router(transactions.router)

# Resolve project root directory for serving frontend static files
BASE_DIR = Path(__file__).resolve().parent.parent


@app.get("/ui")
def open_frontend():
    """Serve the digital banking web portal."""
    return FileResponse(BASE_DIR / "frontend" / "index.html")


@app.get("/")
def read_root():
    """Basic root endpoint confirming server status."""
    return {
        "bank_name": APP_NAME,
        "environment": APP_ENV,
        "message": "Banking API Server is running"
    }


@app.get("/api/v1/health")
def health_check():
    """Check API service and live PostgreSQL database connectivity."""
    db_is_up = check_db_connection()

    return {
        "status": "ONLINE" if db_is_up else "DEGRADED",
        "service": f"{APP_NAME} Core API",
        "environment": APP_ENV,
        "database": "connected" if db_is_up else "disconnected",
        "ai_module": "not_connected_yet"
    }