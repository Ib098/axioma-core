"""DTOs para entrada, atualização e saída de dados de processos judiciais."""

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.domain.models.processo import FaseProcessual
from src.domain.services.validador_cnj import ValidadorCNJ


class CriarProcessoDTO(BaseModel):
    """Payload de entrada para abertura de uma nova pasta processual."""

    numero_cnj: str = Field(
        ...,
        description="Numeração única no formato canônico ou contínuo de 20 dígitos",
        examples=["0001234-56.2024.8.10.0001"],
    )
    cliente_id: uuid.UUID = Field(
        ...,
        description="Identificador único do cliente no sistema",
    )
    titulo: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Identificação sucinta da ação judicial",
        examples=["Ação de Cobrança de Honorários"],
    )
    data_distribuicao: date | None = Field(
        default=None,
        description="Data formal da distribuição da ação",
    )
    metadados: dict[str, Any] = Field(
        default_factory=dict,
        description="Atributos adicionais flexíveis (vara, comarca, valor da causa)",
    )

    @field_validator("numero_cnj")
    @classmethod
    def validar_e_formatar_cnj(cls, v: str) -> str:
        """Assegura a validade matemática do CNJ e armazena no padrão formatado."""
        dados = ValidadorCNJ.validar(v)
        return dados.formatado


class AtualizarFaseProcessoDTO(BaseModel):
    """Payload para solicitar a evolução da fase processual."""

    nova_fase: FaseProcessual = Field(
        ...,
        description="Nova fase de destino na máquina de estados",
    )


class ProcessoResponseDTO(BaseModel):
    """Contrato de saída serializado para a pasta processual."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    numero_cnj: str
    cliente_id: uuid.UUID
    titulo: str
    fase: FaseProcessual
    data_distribuicao: date | None
    metadados: dict[str, Any]
    criado_em: datetime
    atualizado_em: datetime
