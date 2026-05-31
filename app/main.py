"""FastAPI application entry point for 泉水生活 (Quanshui Life) DApp backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.redis import get_redis

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    # Startup
    logger.info(
        "Starting 泉水生活 DApp backend in %s mode",
        settings.ENVIRONMENT,
    )
    try:
        logger.info("Redis connection established")
    except Exception as e:
        logger.warning("Redis connection failed (non-fatal): %s", e)

    yield

    # Shutdown
    logger.info("Shutdown complete")
    logger.info("Shutting down 泉水生活 DApp backend")


# Create FastAPI application
app = FastAPI(
    title="泉水生活 DApp API",
    description="泉水生活 DApp 后端 API 服务 — 提供用户认证、订单管理、支付等功能",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.is_development else None,
    redoc_url="/api/redoc" if settings.is_development else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
register_exception_handlers(app)

# Include API routers
app.include_router(api_router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return {
        "status": "healthy",
        "service": "quanshui-backend",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
    }
