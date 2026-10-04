"""Roteadores da API agrupados por contexto de domínio."""

from src.api.routers.dashboard_router import router as dashboard_router
from src.api.routers.ledger_router import router as ledger_router
from src.api.routers.prazo_router import router as prazo_router
from src.api.routers.processo_router import router as processo_router

__all__ = [
    "processo_router",
    "ledger_router",
    "prazo_router",
    "dashboard_router",
]