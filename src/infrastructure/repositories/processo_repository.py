"""Repositório de persistência para pastas processuais via SQLAlchemy 2.0."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, DateTime, String, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.models.processo import FaseProcessual, Processo
from src.infrastructure.database.connection import Base

if TYPE_CHECKING:
    from src.infrastructure.repositories.prazo_repository import PrazoModel


class ProcessoModel(Base):
    """Mapeamento objeto-relacional (ORM) da tabela de processos judiciais."""

    __tablename__ = "processos"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    numero_cnj: Mapped[str] = mapped_column(
        String(25),
        unique=True,
        index=True,
        nullable=False,
    )
    cliente_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    titulo: Mapped[str] = mapped_column(String(255), nullable=False)
    fase: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=FaseProcessual.DISTRIBUICAO.value,
    )
    data_distribuicao: Mapped[date | None] = mapped_column(Date, nullable=True)
    metadados: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    prazos: Mapped[list["PrazoModel"]] = relationship(
        back_populates="processo",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class ProcessoRepository:
    """Implementação concreta de persistência para o agregado de Processo."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_domain(model: ProcessoModel) -> Processo:
        """Converte o modelo ORM para a entidade pura de domínio."""
        return Processo(
            id=model.id,
            numero_cnj=model.numero_cnj,
            cliente_id=model.cliente_id,
            titulo=model.titulo,
            fase=FaseProcessual(model.fase),
            data_distribuicao=model.data_distribuicao,
            metadados=model.metadados,
            criado_em=model.criado_em,
            atualizado_em=model.atualizado_em,
        )

    @staticmethod
    def _to_model(entity: Processo) -> ProcessoModel:
        """Converte a entidade de domínio para o modelo ORM."""
        return ProcessoModel(
            id=entity.id,
            numero_cnj=entity.numero_cnj,
            cliente_id=entity.cliente_id,
            titulo=entity.titulo,
            fase=entity.fase.value,
            data_distribuicao=entity.data_distribuicao,
            metadados=entity.metadados,
            criado_em=entity.criado_em,
            atualizado_em=entity.atualizado_em,
        )

    async def salvar(self, processo: Processo) -> Processo:
        """Persiste um processo novo ou atualiza o estado de um existente."""
        model = await self._session.get(ProcessoModel, processo.id)
        if model is None:
            model = self._to_model(processo)
            self._session.add(model)
        else:
            model.numero_cnj = processo.numero_cnj
            model.cliente_id = processo.cliente_id
            model.titulo = processo.titulo
            model.fase = processo.fase.value
            model.data_distribuicao = processo.data_distribuicao
            model.metadados = processo.metadados
            model.atualizado_em = processo.atualizado_em

        await self._session.flush()
        return self._to_domain(model)

    async def obter_por_cnj(self, numero_cnj: str) -> Processo | None:
        """Localiza um processo pelo número oficial cadastrado."""
        stmt = select(ProcessoModel).where(ProcessoModel.numero_cnj == numero_cnj)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def obter_por_id(self, processo_id: uuid.UUID) -> Processo | None:
        """Busca o processo pela sua chave primária UUID."""
        model = await self._session.get(ProcessoModel, processo_id)
        return self._to_domain(model) if model else None
