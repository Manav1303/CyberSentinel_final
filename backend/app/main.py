import logging

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.agents import router as agents_router
from app.api.v1.authorizations import router as authorizations_router
from app.api.v1.automation import router as automation_router
from app.api.v1.catalog import router as catalog_router
from app.api.v1.health import router as health_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.metrics import router as metrics_router
from app.api.v1.remediation import router as remediation_router
from app.api.v1.scans import router as scans_router
from app.api.v1.targets import router as targets_router
from app.core.access import require_access
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("cybersentinel.api")


def create_app() -> FastAPI:
    settings.check_shared_access()
    local = settings.app_env == "development"
    application = FastAPI(
        dependencies=[Depends(require_access)],
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if local else None,
        redoc_url="/redoc" if local else None,
        openapi_url="/openapi.json" if local else None,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    application.include_router(health_router, prefix=settings.api_v1_prefix)
    application.include_router(targets_router, prefix=settings.api_v1_prefix)
    application.include_router(authorizations_router, prefix=settings.api_v1_prefix)
    application.include_router(remediation_router, prefix=settings.api_v1_prefix)
    application.include_router(scans_router, prefix=settings.api_v1_prefix)
    application.include_router(agents_router, prefix=settings.api_v1_prefix)
    application.include_router(intelligence_router, prefix=settings.api_v1_prefix)
    application.include_router(automation_router, prefix=settings.api_v1_prefix)
    application.include_router(catalog_router, prefix=settings.api_v1_prefix)
    application.include_router(metrics_router)
    logger.info("CyberSentinel API initialized (env=%s)", settings.app_env)
    return application


app = create_app()
