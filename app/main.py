from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.routes import router
from app.models.database import DatabaseConnection
from app.core.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("Starting up application...")

    # Initialize database
    db_conn = DatabaseConnection(settings.database_url)
    db_conn.create_tables()
    print(f"Database initialized at: {settings.database_url}")

    # Create FAISS directory if needed
    import os
    os.makedirs(settings.faiss_persist_directory, exist_ok=True)
    print(f"FAISS directory: {settings.faiss_persist_directory}")

    yield

    # Shutdown
    print("Shutting down application...")


# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router, prefix="/api/v1", tags=["SQL Generator"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Text-to-SQL Generator API",
        "version": settings.api_version,
        "docs": "/docs",
        "health": "/api/v1/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
