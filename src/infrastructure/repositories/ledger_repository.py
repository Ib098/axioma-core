"""Repositório de persistência contábil e auditoria financeira sob partidas dobradas."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.ledger import (
    Conta,
    EntradaContabil,
    TipoNaturezaConta,
    TipoOperacao,
    TransacaoContabil,
)
from src.infrastructure.database.connection import Base


class ContaModel(Base):
    """Mapeamento ORM para contas do plano contábil do escritório."""

    __tablename__ = "contas"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    natureza: Mapped[str] = mapped_column(String(30), nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TransacaoModel(Base):
    """Mapeamento ORM para transações fechadas do livro-razão."""

    __tablename__ = "transacoes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    referencia_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    entradas: Mapped[list["EntradaModel"]] = relationship(
        back_populates="transacao",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class EntradaModel(Base):
    """Mapeamento ORM para as pernas de débito/crédito individuais."""

    __tablename__ = "entradas_contabeis"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    transacao_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("transacoes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    conta_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("contas.id"),
        nullable=False,
        index=True,
    )
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)

    transacao: Mapped["TransacaoModel"] = relationship(back_populates="entradas")


class LedgerRepository:
    """Implementação concreta para persistência contábil atômica."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _conta_to_domain(model: ContaModel) -> Conta:
        return Conta(
            id=model.id,
            codigo=model.codigo,
            nome=model.nome,
            natureza=TipoNaturezaConta(model.natureza),
            ativa=model.ativa,
        )

    @staticmethod
    def _transacao_to_domain(model: TransacaoModel) -> TransacaoContabil:
        entradas = [
            EntradaContabil(
                id=e.id,
                conta_id=e.conta_id,
                tipo=TipoOperacao(e.tipo),
                valor=e.valor,
            )
            for e in model.entradas
        ]
        return TransacaoContabil(
            id=model.id,
            descricao=model.descricao,
            referencia_id=model.referencia_id,
            data_hora=model.data_hora,
            entradas=entradas,
        )

    async def salvar_conta(self, conta: Conta) -> Conta:
        """Cadastra ou atualiza uma conta contábil no plano."""
        model = await self._session.get(ContaModel, conta.id)
        if model is None:
            model = ContaModel(
                id=conta.id,
                codigo=conta.codigo,
                nome=conta.nome,
                natureza=conta.natureza.value,
                ativa=conta.ativa,
            )
            self._session.add(model)
        else:
            model.codigo = conta.codigo
            model.nome = conta.nome
            model.natureza = conta.natureza.value
            model.ativa = conta.ativa

        await self._session.flush()
        return self._conta_to_domain(model)

    async def obter_conta_por_id(self, conta_id: uuid.UUID) -> Conta | None:
        """Localiza a conta pelo ID para validação antes de lançamentos."""
        model = await self._session.get(ContaModel, conta_id)
        return self._conta_to_domain(model) if model else None

    async def obter_conta_por_codigo(self, codigo: str) -> Conta | None:
        """Localiza a conta pelo seu código estruturado no plano analítico."""
        stmt = select(ContaModel).where(ContaModel.codigo == codigo)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._conta_to_domain(model) if model else None

    async def salvar_transacao(self, transacao: TransacaoContabil) -> TransacaoContabil:
        """Persiste atomicamente uma transação e todas as suas pernas contábeis."""
        transacao_model = TransacaoModel(
            id=transacao.id,
            descricao=transacao.descricao,
            referencia_id=transacao.referencia_id,
            data_hora=transacao.data_hora,
            entradas=[
                EntradaModel(
                    id=e.id,
                    conta_id=e.conta_id,
                    tipo=e.tipo.value,
                    valor=e.valor,
                )
                for e in transacao.entradas
            ],
        )

        self._session.add(transacao_model)
        await self._session.flush()
        return self._transacao_to_domain(transacao_model)
