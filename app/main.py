
from fastapi import FastAPI

from app.config import settings
from app.auth_api import router as auth_router
from app.support_api import router as support_router
from app.agent_api import router as agent_router


# Initialize FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="Agentic AI Customer Support and Refund Management System",
    version="1.0.0"
)


# Register API routers
app.include_router(auth_router)
app.include_router(support_router)
app.include_router(agent_router)


@app.get("/")
def home():
    return {
        "project": "Resolvia AI",
        "message": "Welcome to Resolvia AI Customer Support Agent!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
        "model_provider": settings.model_provider
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
