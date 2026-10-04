"""Testes de integração para persistência atômica de processos e livro-razão no PostgreSQL."""

import uuid
from collections.abc import AsyncGenerator
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from src.domain.models.ledger import (
    Conta,
    EntradaContabil,
    TipoNaturezaConta,
    TipoOperacao,
    TransacaoContabil,
)
from src.domain.models.processo import FaseProcessual, Processo
from src.infrastructure.database.connection import Base, db_settings
from src.infrastructure.repositories.ledger_repository import LedgerRepository
from src.infrastructure.repositories.processo_repository import ProcessoRepository


@pytest.fixture
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    """Cria uma engine com NullPool para isolar as conexões no Event Loop ativo do teste."""
    engine = create_async_engine(
        db_settings.async_url,
        poolclass=NullPool,
    )
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def preparar_esquema_banco(test_engine: AsyncEngine) -> AsyncGenerator[None, None]:
    """Garante que a estrutura de tabelas esteja limpa e recriada para cada teste."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def session(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """Fornece uma sessão assíncrona isolada vinculada à engine do teste atual."""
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
class TestPersistenciaIntegrada:
    """Valida garantias ACID, tipos numéricos exatos e constraints relacionais."""

    async def test_persistir_contas_e_transacao_balanceada(
        self,
        session: AsyncSession,
    ) -> None:
        """Assegura a persistência em partidas dobradas e a precisão do tipo Numeric."""
        repo = LedgerRepository(session)

        conta_ativo = Conta(
            codigo="1.1.01.001",
            nome="Banco Santander - Operacional",
            natureza=TipoNaturezaConta.ATIVO,
        )
        conta_receita = Conta(
            codigo="3.1.01.001",
            nome="Honorários de Êxito",
            natureza=TipoNaturezaConta.RECEITA,
        )

        conta_ativo_db = await repo.salvar_conta(conta_ativo)
        conta_receita_db = await repo.salvar_conta(conta_receita)
        await session.commit()

        valor_honorarios = Decimal("12850.75")
        transacao = TransacaoContabil(
            descricao="Levantamento judicial referente a honorários de êxito",
            referencia_id="0001234-56.2024.8.10.0001",
            entradas=[
                EntradaContabil(
                    conta_id=conta_ativo_db.id,
                    tipo=TipoOperacao.DEBITO,
                    valor=valor_honorarios,
                ),
                EntradaContabil(
                    conta_id=conta_receita_db.id,
                    tipo=TipoOperacao.CREDITO,
                    valor=valor_honorarios,
                ),
            ],
        )

        transacao_db = await repo.salvar_transacao(transacao)
        await session.commit()

        assert transacao_db.id == transacao.id
        assert len(transacao_db.entradas) == 2
        assert transacao_db.total_debitos == valor_honorarios
        assert transacao_db.total_creditos == valor_honorarios
        assert isinstance(transacao_db.entradas[0].valor, Decimal)
        assert transacao_db.entradas[0].valor == Decimal("12850.75")

    async def test_persistir_processo_com_metadados_jsonb(
        self,
        session: AsyncSession,
    ) -> None:
        """Verifica a persistência de processos, campos JSONB e integridade de enums."""
        repo = ProcessoRepository(session)
        cliente_id = uuid.uuid4()

        processo = Processo(
            numero_cnj="0000000-07.2024.8.10.0001",
            cliente_id=cliente_id,
            titulo="Ação Declaratória de Inexistência de Débito",
            fase=FaseProcessual.DISTRIBUICAO,
            data_distribuicao=date(2024, 1, 15),
            metadados={
                "vara": "1ª Vara Cível",
                "comarca": "Imperatriz",
                "valor_causa": 45000.00,
                "partes": {"autor": "Empresa Alfa", "reu": "Banco Beta"},
            },
        )

        processo_salvo = await repo.salvar(processo)
        await session.commit()

        processo_consultado = await repo.obter_por_cnj("0000000-07.2024.8.10.0001")
        assert processo_consultado is not None
        assert processo_consultado.id == processo_salvo.id
        assert processo_consultado.cliente_id == cliente_id
        assert processo_consultado.fase == FaseProcessual.DISTRIBUICAO
        assert processo_consultado.metadados["comarca"] == "Imperatriz"
        assert processo_consultado.metadados["partes"]["reu"] == "Banco Beta"

    async def test_rejeitar_cnj_duplicado_no_banco(
        self,
        session: AsyncSession,
    ) -> None:
        """Garante que a constraint UNIQUE do PostgreSQL proteja contra duplicidade de CNJ."""
        repo = ProcessoRepository(session)
        cnj = "0000000-07.2024.8.10.0001"

        proc1 = Processo(
            numero_cnj=cnj,
            cliente_id=uuid.uuid4(),
            titulo="Primeira Ação",
        )
        await repo.salvar(proc1)
        await session.commit()

        proc2 = Processo(
            numero_cnj=cnj,
            cliente_id=uuid.uuid4(),
            titulo="Segunda Ação com mesmo CNJ",
        )

        # O flush() acionado por salvar() dispara a violação de constraint no banco
        with pytest.raises(IntegrityError):
            await repo.salvar(proc2)
            await session.commit()
