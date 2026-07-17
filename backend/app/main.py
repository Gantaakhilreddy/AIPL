from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import time

from app.core.config import settings
from app.core.logging import logger
from app.core.exceptions import register_exception_handlers
from app.utils.response import success_response


class RequestLoggingMiddleware:
    """Pure ASGI middleware for logging — avoids BaseHTTPMiddleware CORS issues."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.time()
        method = scope.get("method", "")
        path = scope.get("path", "")

        status_code = 0

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 0)
            await send(message)

        await self.app(scope, receive, send_wrapper)

        duration = (time.time() - start) * 1000
        logger.info(f"{method} {path} -> {status_code} ({duration:.1f} ms)")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
    )

    # ----------------------------
    # Middleware (order matters: last registered = first to execute)
    # ----------------------------
    # RequestLoggingMiddleware registered first, runs AFTER CORS
    app.add_middleware(RequestLoggingMiddleware)

    # CORSMiddleware registered last, runs FIRST — intercepts OPTIONS preflight
    origins = settings.BACKEND_CORS_ORIGINS
    if settings.ENV == "development":
        origins = ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True if origins != ["*"] else False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ----------------------------
    # Exception Handlers
    # ----------------------------
    register_exception_handlers(app)

    # ----------------------------
    # Routers
    # ----------------------------
    from app.api.v1.routes.auth import router as auth_router
    from app.api.v1.routes.dashboard import router as dashboard_router
    from app.api.v1.routes.roadmap import router as roadmap_router
    from app.api.v1.routes.progress import router as progress_router
    from app.api.v1.routes.mentor import router as mentor_router
    from app.api.v1.routes.analytics import router as analytics_router
    from app.api.v1.routes.quiz import router as quiz_router
    from app.api.v1.routes.gamification import router as gamification_router
    from app.api.v1.routes.calendar import router as calendar_router
    from app.api.v1.routes.export import router as export_router

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(roadmap_router, prefix="/api/v1")
    app.include_router(progress_router, prefix="/api/v1")
    app.include_router(mentor_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(quiz_router, prefix="/api/v1")
    app.include_router(gamification_router, prefix="/api/v1")
    app.include_router(calendar_router, prefix="/api/v1")
    app.include_router(export_router, prefix="/api/v1")

    # ----------------------------
    # Root
    # ----------------------------
    @app.get("/", tags=["Root"])
    async def root():
        return success_response(
            data={
                "project": settings.PROJECT_NAME,
                "version": "1.0.0",
                "docs": "/docs",
                "redoc": "/redoc",
                "health": "/health",
            },
            message="AI Roadmap Platform API",
        )

    # ----------------------------
    # Health
    # ----------------------------
    @app.get("/health", tags=["Health"])
    async def health():
        return success_response(
            data={"status": "healthy"},
            message="Service is healthy",
        )

    return app


app = create_app()