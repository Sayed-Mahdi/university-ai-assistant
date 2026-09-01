from fastapi import FastAPI

from app.api.router import api_router

app = FastAPI(
    title="University AI Assistant",
    description="A grounded AI assistant for university information.",
    version="0.1.0",
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "message": "University AI Assistant API",
        "documentation": "/docs",
    }