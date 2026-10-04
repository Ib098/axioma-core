"""DTOs para gestão de contas contábeis e lançamentos no livro-razão."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.domain.models.ledger import TipoNaturezaConta, TipoOperacao


class CriarContaDTO(BaseModel):
    """Payload para abertura de conta no plano analítico do escritório."""

    codigo: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Classificação hierárquica contábil",
        examples=["1.1.01.001"],
    )
    nome: str = Field(
        ...,
        min_length=3,
        max_length=120,
        description="Nome representativo da conta",
        examples=["Banco Itaú - Conta Operacional"],
    )
    natureza: TipoNaturezaConta = Field(
        ...,
        description="Natureza patrimonial ou de resultado",
    )


class ContaResponseDTO(BaseModel):
    """Contrato de saída para contas contábeis."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo: str
    nome: str
    natureza: TipoNaturezaConta
    ativa: bool


class EntradaContabilDTO(BaseModel):
    """Representação de uma perna (débito ou crédito) na solicitação de transação."""

    conta_id: uuid.UUID = Field(..., description="ID da conta contábil de destino")
    tipo: TipoOperacao = Field(..., description="DEBITO ou CREDITO")
    valor: Decimal = Field(
        ...,
        gt=Decimal("0.00"),
        decimal_places=2,
        description="Valor monetário com exatas duas casas decimais",
        examples=[Decimal("1500.50")],
    )


class CriarTransacaoDTO(BaseModel):
    """Payload de entrada para registrar uma transação em partidas dobradas."""

    descricao: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Histórico descritivo da movimentação contábil",
        examples=["Levantamento de Alvará Judicial ref. Sucumbência"],
    )
    referencia_id: str | None = Field(
        default=None,
        description="Chave externa opcional (ex: CNJ do processo, contrato, fatura)",
    )
    entradas: list[EntradaContabilDTO] = Field(
        ...,
        min_length=2,
        description="Mínimo de duas pernas contábeis para garantir o balanceamento",
    )

    @field_validator("entradas")
    @classmethod
    def validar_balanceamento_preliminar(
        cls, entradas: list[EntradaContabilDTO]
    ) -> list[EntradaContabilDTO]:
        """Garante preliminarmente na entrada que sum(Débitos) == sum(Créditos)."""
        total_debitos = sum(
            (e.valor for e in entradas if e.tipo == TipoOperacao.DEBITO),
            start=Decimal("0.00"),
        )
        total_creditos = sum(
            (e.valor for e in entradas if e.tipo == TipoOperacao.CREDITO),
            start=Decimal("0.00"),
        )

        if total_debitos != total_creditos:
            diferenca = total_debitos - total_creditos
            raise ValueError(
                f"Transação desbalanceada: Débitos ({total_debitos}) != Créditos ({total_creditos}). "
                f"Diferença: {diferenca}."
            )
        return entradas


class EntradaResponseDTO(BaseModel):
    """Contrato de saída para pernas contábeis individuais."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conta_id: uuid.UUID
    tipo: TipoOperacao
    valor: Decimal


class TransacaoResponseDTO(BaseModel):
    """Contrato de saída de uma transação finalizada e balanceada."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    descricao: str
    referencia_id: str | None
    data_hora: datetime
    total_debitos: Decimal
    total_creditos: Decimal
    entradas: list[EntradaResponseDTO]
