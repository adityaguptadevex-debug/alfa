"""FastAPI application entrypoint for Resume AI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router

app = FastAPI(
    title="Resume AI",
    description="AI-powered resume customizer and builder",
    version="1.0.0",
)

# CORS – allow Streamlit frontend and local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
async def root():
    return {
        "app": "Resume AI",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Readiness check used by start.sh before launching Streamlit."""
    return {"status": "ok"}
