from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.limiter import limiter
from app.database.client import mongo
from app.routes import admin, agents, auth, contacts, emergency, hospitals, notifications

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    try:
        await mongo.connect()
    except Exception as exc:
        logger.error("MongoDB connection or setup failed (%s).", type(exc).__name__)
        application.state.database_error = "MongoDB connection or setup failed."
    yield
    await mongo.close()


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    description="Agentic emergency assistance platform",
    version="0.1.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(emergency.router, prefix=settings.api_prefix)
app.include_router(hospitals.router, prefix=settings.api_prefix)
app.include_router(contacts.router, prefix=settings.api_prefix)
app.include_router(agents.router, prefix=settings.api_prefix)
app.include_router(notifications.router, prefix=settings.api_prefix)


@app.get("/health")
async def health_check() -> dict[str, str]:
    database_status = "connected" if mongo.database is not None else "unavailable" if getattr(app.state, "database_error", None) else "not_configured"
    return {
        "status": "ok",
        "service": "safelife-ai",
        "database": database_status,
    }
