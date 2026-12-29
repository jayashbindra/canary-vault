"""CanaryVault FastAPI entrypoint with auto DB initialization, seeding, and security guard middleware."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.cache import store
from app.config import get_settings
from app.core.security import find_forbidden_keys
from app.core.ws_manager import ws_manager
from app.database import get_session_factory, init_db
from app.routers import auth, bank, demo, drills, duress, radar, reports, scam_check, vault, ws
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    await init_db()
    await store.connect()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    yield
    await store.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Two-Way Banking Security & Self-Defending Data Platform.\n\n"
            "**Security Invariant:** CanaryVault NEVER requests, accepts, or stores "
            "a user's UPI PIN, net-banking password, OTP, or raw Aadhaar/PAN files."
        ),
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def forbidden_credential_guard(request: Request, call_next):
        """Reject any JSON mutation carrying prohibited credential/KYC field names."""
        if request.method in ("POST", "PUT", "PATCH"):
            content_type = request.headers.get("content-type", "")
            if "application/json" in content_type.lower():
                body = await request.body()
                if body:
                    try:
                        parsed = json.loads(body)
                    except json.JSONDecodeError:
                        parsed = None
                    if parsed is not None:
                        forbidden = find_forbidden_keys(parsed)
                        if forbidden:
                            return JSONResponse(
                                status_code=400,
                                content={
                                    "detail": (
                                        "Security policy violation: CanaryVault never accepts "
                                        f"prohibited fields ({', '.join(sorted(set(forbidden)))}). "
                                        "Never share UPI PIN, OTP, net-banking password, or Aadhaar/PAN files."
                                    )
                                },
                            )
        return await call_next(request)

    # Register CORSMiddleware last so it runs outermost (attaches headers to 400 guards too).
    # Regex permits optional trailing slash sent by certain embedded webviews on localhost.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?/?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.api_prefix
    app.include_router(auth.router, prefix=prefix)
    app.include_router(scam_check.router, prefix=prefix)
    app.include_router(radar.router, prefix=prefix)
    app.include_router(reports.router, prefix=prefix)
    app.include_router(vault.router, prefix=prefix)
    app.include_router(duress.router, prefix=prefix)
    app.include_router(drills.router, prefix=prefix)
    app.include_router(bank.router, prefix=prefix)
    app.include_router(demo.router, prefix=prefix)
    app.include_router(ws.router)

    @app.get(f"{prefix}/health", tags=["Health"], summary="Service health & backend fallback modes")
    async def health():
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "database_mode": settings.db_backend,
            "cache_mode": store.mode,
            "demo_mode": settings.enable_demo_mode,
            "ws_connections": ws_manager.connection_counts(),
        }

    return app


app = create_app()
