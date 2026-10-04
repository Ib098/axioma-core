"""Provedores de injeção de dependência (DI) para rotas e controladores FastAPI."""

from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.use_cases.calcular_prazo import CalcularPrazoUseCase
from src.application.use_cases.cumprir_prazo import CumprirPrazoUseCase
from src.application.use_cases.lancar_transacao import LancarTransacaoUseCase
from src.application.use_cases.registar_processo import RegistarProcessoUseCase
from src.application.use_cases.vincular_prazo_processo import (
    VincularPrazoProcessoUseCase,
)
from src.infrastructure.database.connection import get_db_session
from src.infrastructure.repositories.ledger_repository import LedgerRepository
from src.infrastructure.repositories.prazo_repository import PrazoRepository
from src.infrastructure.repositories.processo_repository import ProcessoRepository


async def get_session(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[AsyncSession, None]:
    """Injeta a sessão transacional ativa do banco de dados."""
    yield session


def get_processo_repository(
    session: AsyncSession = Depends(get_session),
) -> ProcessoRepository:
    """Instancia o repositório concreto de processos com a sessão transacional."""
    return ProcessoRepository(session)


def get_ledger_repository(
    session: AsyncSession = Depends(get_session),
) -> LedgerRepository:
    """Instancia o repositório concreto contábil e de partidas dobradas."""
    return LedgerRepository(session)


def get_prazo_repository(
    session: AsyncSession = Depends(get_session),
) -> PrazoRepository:
    """Instancia o repositório concreto de prazos judiciais."""
    return PrazoRepository(session)


def get_registar_processo_use_case(
    repo: ProcessoRepository = Depends(get_processo_repository),
) -> RegistarProcessoUseCase:
    """Constrói o caso de uso de abertura de processos com injeção do repositório."""
    return RegistarProcessoUseCase(repo)


def get_lancar_transacao_use_case(
    repo: LedgerRepository = Depends(get_ledger_repository),
) -> LancarTransacaoUseCase:
    """Constrói o caso de uso de lançamento contábil com injeção do repositório."""
    return LancarTransacaoUseCase(repo)


def get_calcular_prazo_use_case() -> CalcularPrazoUseCase:
    """Instancia o caso de uso de apuração determinística de prazos."""
    return CalcularPrazoUseCase()


def get_vincular_prazo_use_case(
    processo_repo: ProcessoRepository = Depends(get_processo_repository),
    prazo_repo: PrazoRepository = Depends(get_prazo_repository),
) -> VincularPrazoProcessoUseCase:
    """Constrói o caso de uso de vinculação formal de prazo a um processo."""
    return VincularPrazoProcessoUseCase(processo_repo, prazo_repo)


def get_cumprir_prazo_use_case(
    prazo_repo: PrazoRepository = Depends(get_prazo_repository),
) -> CumprirPrazoUseCase:
    """Constrói o caso de uso de baixa e verificação de tempestividade de prazo."""
    return CumprirPrazoUseCase(prazo_repo)
