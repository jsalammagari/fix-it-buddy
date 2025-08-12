from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import time
import logging
import os
from typing import Dict, Any
from fastapi.staticfiles import StaticFiles

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Fix-It Buddy",
    description="Smart Troubleshooting Assistant for Home Appliances",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Update this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Application routes
from api.chat import router as chat_router
from api.agent_api import router as agent_router
from api.ingestion_api import router as ingestion_router
from api.search_api import router as search_router

app.include_router(chat_router)
app.include_router(agent_router)
app.include_router(ingestion_router)
app.include_router(search_router)

@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "ok",
        "version": app.version,
        "service": "Fix-It Buddy API",
    }

@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Fix-It Buddy",
        "description": "Smart Troubleshooting Assistant for Home Appliances",
        "documentation": "/docs",
    }

# This will be expanded as we add more functionality
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
