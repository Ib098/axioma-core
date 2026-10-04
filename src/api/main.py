"""Ponto de entrada da aplicação FastAPI e configuração de handlers globais."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.api.routers import (
    dashboard_router,
    ledger_router,
    prazo_router,
    processo_router,
)
from src.domain.exceptions import AxiomaDomainError
from src.infrastructure.database.connection import Base, engine


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Ciclo de vida assíncrono: assegura a criação do esquema relacional ao iniciar."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Axioma — Deterministic Legal & Financial Engine",
    version="0.1.0",
    description=(
        "Núcleo transacional de alta integridade para governança contábil, "
        "auditoria patrimonial e controladoria jurídica."
    ),
    lifespan=lifespan,
)


@app.exception_handler(AxiomaDomainError)
async def domain_exception_handler(
    request: Request,
    exc: AxiomaDomainError,
) -> JSONResponse:
    """Captura e serializa violações de regras puras de domínio em respostas HTTP 422."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error_type": exc.__class__.__name__,
            "message": exc.message,
            "details": exc.details,
            "path": request.url.path,
        },
    )


app.include_router(processo_router, prefix="/api/v1")
app.include_router(ledger_router, prefix="/api/v1")
app.include_router(prazo_router, prefix="/api/v1")
app.include_router(dashboard_router)


@app.get("/health", tags=["Infraestrutura"], status_code=status.HTTP_200_OK)
async def health_check() -> dict[str, str]:
    """Endpoint de verificação de disponibilidade do serviço."""
    return {"status": "healthy", "service": "axioma-core"}