# backend/main.py - Smart Banking AI Main FastAPI Server

from fastapi import FastAPI
from backend.config import APP_NAME, APP_ENV
from backend.database import check_db_connection

# Step 1: FastAPI App tayar kar (Title direct .env madhun yetoy - Reusable Template)
app = FastAPI(
    title=APP_NAME,
    version="1.0.0",
    description="Smart Banking AI Core Backend with PostgreSQL"
)


# Root endpoint: Basic welcome route
@app.get("/")
def read_root():
    return {
        "bank_name": APP_NAME,
        "environment": APP_ENV,
        "message": "Banking API Server is running"
    }


# Versioned Health Check endpoint (Live PostgreSQL Check)
@app.get("/api/v1/health")
def health_check():
    # Live database la ping kar (True kinva False return hoil)
    db_is_up = check_db_connection()

    return {
        "status": "ONLINE" if db_is_up else "DEGRADED",
        "service": f"{APP_NAME} Core API",
        "environment": APP_ENV,
        "database": "connected" if db_is_up else "disconnected",
        "ai_module": "not_connected_yet"
    }