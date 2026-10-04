"""Repositório de persistência relacional para prazos processuais via SQLAlchemy 2.0."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.prazo import (
    PrazoProcessual,
    StatusPrazo,
    TipoComunicacao,
    TipoContagem,
)
from src.infrastructure.database.connection import Base
from src.infrastructure.repositories.processo_repository import ProcessoModel


class PrazoModel(Base):
    """Mapeamento objeto-relacional para controle de prazos processuais."""

    __tablename__ = "prazos_processuais"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    processo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("processos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    dias_totais: Mapped[int] = mapped_column(Integer, nullable=False)
    tipo_comunicacao: Mapped[str] = mapped_column(String(30), nullable=False)
    tipo_contagem: Mapped[str] = mapped_column(String(30), nullable=False)
    data_base: Mapped[date] = mapped_column(Date, nullable=False)
    data_publicacao: Mapped[date] = mapped_column(Date, nullable=False)
    data_inicio_contagem: Mapped[date] = mapped_column(Date, nullable=False)
    data_vencimento: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(30),
        default=StatusPrazo.PENDENTE.value,
        nullable=False,
        index=True,
    )
    data_cumprimento: Mapped[date | None] = mapped_column(Date, nullable=True)
    observacao_cumprimento: Mapped[str | None] = mapped_column(String(500), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    processo: Mapped[ProcessoModel] = relationship(back_populates="prazos")


class PrazoRepository:
    """Repositório assíncrono para gestão de ciclo de vida de prazos forenses."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_domain(model: PrazoModel) -> PrazoProcessual:
        return PrazoProcessual(
            id=model.id,
            processo_id=model.processo_id,
            descricao=model.descricao,
            dias_totais=model.dias_totais,
            tipo_comunicacao=TipoComunicacao(model.tipo_comunicacao),
            tipo_contagem=TipoContagem(model.tipo_contagem),
            data_base=model.data_base,
            data_publicacao=model.data_publicacao,
            data_inicio_contagem=model.data_inicio_contagem,
            data_vencimento=model.data_vencimento,
            status=StatusPrazo(model.status),
            data_cumprimento=model.data_cumprimento,
            observacao_cumprimento=model.observacao_cumprimento,
            criado_em=model.criado_em,
            atualizado_em=model.atualizado_em,
        )

    @staticmethod
    def _to_model(entity: PrazoProcessual) -> PrazoModel:
        return PrazoModel(
            id=entity.id,
            processo_id=entity.processo_id,
            descricao=entity.descricao,
            dias_totais=entity.dias_totais,
            tipo_comunicacao=entity.tipo_comunicacao.value,
            tipo_contagem=entity.tipo_contagem.value,
            data_base=entity.data_base,
            data_publicacao=entity.data_publicacao,
            data_inicio_contagem=entity.data_inicio_contagem,
            data_vencimento=entity.data_vencimento,
            status=entity.status.value,
            data_cumprimento=entity.data_cumprimento,
            observacao_cumprimento=entity.observacao_cumprimento,
            criado_em=entity.criado_em,
            atualizado_em=entity.atualizado_em,
        )

    async def salvar(self, prazo: PrazoProcessual) -> PrazoProcessual:
        """Cadastra um novo prazo ou atualiza seu estado de cumprimento."""
        model = await self._session.get(PrazoModel, prazo.id)
        if model is None:
            model = self._to_model(prazo)
            self._session.add(model)
        else:
            model.status = prazo.status.value
            model.data_cumprimento = prazo.data_cumprimento
            model.observacao_cumprimento = prazo.observacao_cumprimento
            model.atualizado_em = prazo.atualizado_em

        await self._session.flush()
        return self._to_domain(model)

    async def obter_por_id(self, prazo_id: uuid.UUID) -> PrazoProcessual | None:
        """Localiza o prazo por ID."""
        model = await self._session.get(PrazoModel, prazo_id)
        return self._to_domain(model) if model else None

    async def listar_por_processo(self, processo_id: uuid.UUID) -> list[PrazoProcessual]:
        """Recupera todos os prazos vinculados a um processo, ordenados pelo vencimento."""
        stmt = (
            select(PrazoModel)
            .where(PrazoModel.processo_id == processo_id)
            .order_by(PrazoModel.data_vencimento.asc())
        )
        result = await self._session.execute(stmt)
        return [self._to_domain(m) for m in result.scalars().all()]
