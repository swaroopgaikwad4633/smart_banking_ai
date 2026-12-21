# backend/main.py - Smart Banking AI Main FastAPI Server

# ======================== IMPORTS ========================
from fastapi import FastAPI

# [NEW] Laptop var files (jase index.html) cha exact address/path shodhnyasathi
from pathlib import Path

# [NEW] Security Guard: Browser (Frontend) la FastAPI (Backend) sobat bolaychi permission denyasathi
from fastapi.middleware.cors import CORSMiddleware

# [NEW] JSON chya jagi direct HTML webpage (index.html) Chrome madhe dakhavnyasathi
from fastapi.responses import FileResponse

from backend.config import APP_NAME, APP_ENV
from backend.database import check_db_connection
from backend.routers import customers


# ======================== APP SETUP ========================
app = FastAPI(
    title=APP_NAME,
    version="1.0.0",
    description="Smart Banking AI Core Backend with PostgreSQL"
)

# [NEW] CORS Watchman chalu kela -> Ha nasel tar HTML form madhla Register button dablyavar Chrome security error deun request block karto
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # [NEW] Kontyahi frontend URL varun request aali tari allow kar
    allow_credentials=True,   # [NEW] Pudhe login tokens/cookies pathavnyachi permission
    allow_methods=["*"],      # [NEW] GET, POST, PUT, DELETE saglya requests allow kar
    allow_headers=["*"],      # [NEW] JSON data sobat yenare headers allow kar
)

# Customers router (register API) main server la jodla
app.include_router(customers.router)


# ======================== FRONTEND ROUTE ========================
# [NEW] Project chya main folder (smart_banking_ai) cha exact path kadhla
# Moto: main.py pasun 2 step baher yeun 'frontend/index.html' safe padhatine shodhne
BASE_DIR = Path(__file__).resolve().parent.parent

# [NEW] Chrome madhe http://127.0.0.1:8000/ui ughadlyavar tuza bank form open karnyasathi
@app.get("/ui")
def open_frontend():
    return FileResponse(BASE_DIR / "frontend" / "index.html")


# ======================== EXISTING ROUTES (JUNA CODE) ========================
@app.get("/")
def read_root():
    return {
        "bank_name": APP_NAME,
        "environment": APP_ENV,
        "message": "Banking API Server is running"
    }


@app.get("/api/v1/health")
def health_check():
    db_is_up = check_db_connection()

    return {
        "status": "ONLINE" if db_is_up else "DEGRADED",
        "service": f"{APP_NAME} Core API",
        "environment": APP_ENV,
        "database": "connected" if db_is_up else "disconnected",
        "ai_module": "not_connected_yet"
    }