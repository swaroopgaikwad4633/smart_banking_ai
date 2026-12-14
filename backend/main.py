# backend/main.py - Main FastAPI server for AI-Powered Smart Banking Assistant

from fastapi import FastAPI

# Create the FastAPI application instance
app = FastAPI(
    title="Apex Smart Bank - GenAI Banking API",
    description="Enterprise Banking Backend with RAG AI Assistant",
    version="1.0.0"
)


# Root endpoint: basic welcome route
@app.get("/")
def read_root():
    return {
        "bank_name": "Apex Smart Bank",
        "message": "Banking API Server is running"
    }


# Versioned health check endpoint (MNC standard)
@app.get("/api/v1/health")
def health_check():
    return {
        "status": "ONLINE",
        "service": "Smart Banking Core API",
        "database": "not_connected_yet",
        "ai_module": "not_connected_yet"
    }