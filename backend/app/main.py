from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.database.session import get_db
from app.middleware.rate_limit import AuthRateLimitMiddleware
from app.middleware.request_context import RequestContextMiddleware
from app.modules.auth.router import router as auth_router
from app.modules.appointments.router import router as appointments_router
from app.modules.audit.router import router as audit_router
from app.modules.billing.router import router as billing_router
from app.modules.doctors.router import router as doctors_router
from app.modules.encounters.router import router as encounters_router
from app.modules.opd.router import router as opd_router
from app.modules.ipd.router import router as ipd_router
from app.modules.laboratory.router import router as laboratory_router
from app.modules.organizations.router import router as organizations_router
from app.modules.notifications.router import router as notifications_router
from app.modules.organizations.router import router as organizations_router
from app.modules.portal.router import router as portal_router
from app.modules.pharmacy.router import router as pharmacy_router
from app.modules.prescriptions.router import router as prescriptions_router
from app.modules.prescriptions.router import router as prescriptions_router
from app.modules.reports.router import router as reports_router
from app.modules.superadmin.router import router as superadmin_router
from app.modules.patients.router import router as patients_router
from app.modules.users.router import router as users_router


def create_app() -> FastAPI:
    configure_logging(settings.debug)
    app = FastAPI(
        title="MediFlow HMS API",
        version="1.0.0",
        description="Multi-tenant Hospital Management System API",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(AuthRateLimitMiddleware, max_requests=settings.auth_rate_limit_per_minute)

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_request: Request, exc: IntegrityError) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"error": {"code": "conflict", "message": "The operation conflicts with existing data"}},
        )

    @app.get("/health", tags=["system"])
    def health(db: Session = Depends(get_db)) -> JSONResponse:
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(
                status_code=503, content={"status": "unavailable", "service": settings.app_name}
            )
        return JSONResponse(
            content={
                "status": "ok",
                "service": settings.app_name,
                "environment": settings.environment,
                "version": "1.0.0",
            }
        )

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(organizations_router, prefix=settings.api_v1_prefix)
    app.include_router(patients_router, prefix=settings.api_v1_prefix)
    app.include_router(doctors_router, prefix=settings.api_v1_prefix)
    app.include_router(users_router, prefix=settings.api_v1_prefix)
    app.include_router(appointments_router, prefix=settings.api_v1_prefix)
    app.include_router(opd_router, prefix=settings.api_v1_prefix)
    app.include_router(encounters_router, prefix=settings.api_v1_prefix)
    app.include_router(prescriptions_router, prefix=settings.api_v1_prefix)
    app.include_router(billing_router, prefix=settings.api_v1_prefix)
    app.include_router(pharmacy_router, prefix=settings.api_v1_prefix)
    app.include_router(laboratory_router, prefix=settings.api_v1_prefix)
    app.include_router(ipd_router, prefix=settings.api_v1_prefix)
    app.include_router(portal_router, prefix=settings.api_v1_prefix)
    app.include_router(notifications_router, prefix=settings.api_v1_prefix)
    app.include_router(reports_router, prefix=settings.api_v1_prefix)
    app.include_router(audit_router, prefix=settings.api_v1_prefix)
    app.include_router(superadmin_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
