"""Testes de integração para persistência e ciclo de vida de prazos no PostgreSQL."""

import uuid
from collections.abc import AsyncGenerator
from datetime import date

import pytest
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from src.domain.models.prazo import (
    PrazoProcessual,
    StatusPrazo,
    TipoComunicacao,
    TipoContagem,
)
from src.domain.models.processo import FaseProcessual, Processo
from src.infrastructure.database.connection import Base, db_settings
from src.infrastructure.repositories.prazo_repository import PrazoRepository
from src.infrastructure.repositories.processo_repository import ProcessoRepository


@pytest.fixture
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine(db_settings.async_url, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def preparar_esquema_banco(test_engine: AsyncEngine) -> AsyncGenerator[None, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def session(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest.mark.integration
class TestPrazoIntegracaoDB:
    """Valida integridade referencial, foreign keys e persistência de estados."""

    async def test_persistir_e_cumprir_prazo_vinculado(self, session: AsyncSession) -> None:
        processo_repo = ProcessoRepository(session)
        prazo_repo = PrazoRepository(session)

        # 1. Criar e persistir processo na fase canônica inicial
        processo = Processo(
            numero_cnj="0000000-07.2024.8.10.0001",
            cliente_id=uuid.uuid4(),
            titulo="Ação Rescisória",
            fase=FaseProcessual.DISTRIBUICAO,
        )
        proc_salvo = await processo_repo.salvar(processo)
        await session.commit()

        # 2. Criar e salvar prazo processual vinculado
        prazo = PrazoProcessual(
            processo_id=proc_salvo.id,
            descricao="Razões Finais",
            dias_totais=15,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
            data_base=date(2024, 10, 2),
            data_publicacao=date(2024, 10, 3),
            data_inicio_contagem=date(2024, 10, 4),
            data_vencimento=date(2024, 10, 24),
        )
        prazo_salvo = await prazo_repo.salvar(prazo)
        await session.commit()

        assert prazo_salvo.id == prazo.id
        assert prazo_salvo.processo_id == proc_salvo.id
        assert prazo_salvo.status == StatusPrazo.PENDENTE

        # 3. Cumprir e atualizar no banco
        prazo_salvo.cumprir(data_cumprimento=date(2024, 10, 22), observacao="Peticionado")
        await prazo_repo.salvar(prazo_salvo)
        await session.commit()

        # 4. Validar persistência da máquina de estados
        prazo_consultado = await prazo_repo.obter_por_id(prazo_salvo.id)
        assert prazo_consultado is not None
        assert prazo_consultado.status == StatusPrazo.CUMPRIDO_TEMPESTIVO
        assert prazo_consultado.data_cumprimento == date(2024, 10, 22)
        assert prazo_consultado.observacao_cumprimento == "Peticionado"

    async def test_listar_multiplos_prazos_ordenados(self, session: AsyncSession) -> None:
        processo_repo = ProcessoRepository(session)
        prazo_repo = PrazoRepository(session)

        processo = Processo(
            numero_cnj="0000000-07.2024.8.10.0001",
            cliente_id=uuid.uuid4(),
            titulo="Execução de Título Extrajudicial",
        )
        proc_salvo = await processo_repo.salvar(processo)
        await session.commit()

        # Cadastrar prazos com vencimentos distintos
        p1 = PrazoProcessual(
            processo_id=proc_salvo.id,
            descricao="Prazo Mais Distante",
            dias_totais=15,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
            data_base=date(2024, 10, 10),
            data_publicacao=date(2024, 10, 11),
            data_inicio_contagem=date(2024, 10, 14),
            data_vencimento=date(2024, 11, 4),
        )
        p2 = PrazoProcessual(
            processo_id=proc_salvo.id,
            descricao="Prazo Mais Próximo",
            dias_totais=5,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
            data_base=date(2024, 10, 1),
            data_publicacao=date(2024, 10, 2),
            data_inicio_contagem=date(2024, 10, 3),
            data_vencimento=date(2024, 10, 9),
        )

        await prazo_repo.salvar(p1)
        await prazo_repo.salvar(p2)
        await session.commit()

        prazos_ordenados = await prazo_repo.listar_por_processo(proc_salvo.id)
        assert len(prazos_ordenados) == 2
        assert prazos_ordenados[0].descricao == "Prazo Mais Próximo"
        assert prazos_ordenados[1].descricao == "Prazo Mais Distante"
