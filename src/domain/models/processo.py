"""Entidades e máquina de estados do processo judicial."""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any

from src.domain.exceptions import InvalidProcessStateTransitionError


class FaseProcessual(StrEnum):
    """Fases operacionais da esteira processual."""

    DISTRIBUICAO = "DISTRIBUICAO"
    CITACAO = "CITACAO"
    INSTRUCAO = "INSTRUCAO"
    CONCLUSAO_SENTENCA = "CONCLUSAO_SENTENCA"
    RECURSAL = "RECURSAL"
    CUMPRIMENTO_SENTENCA = "CUMPRIMENTO_SENTENCA"
    SUSPENSO = "SUSPENSO"
    ARQUIVADO = "ARQUIVADO"


# Grafo determinístico de transições de estado permitidas
TRANSIÇÕES_VALIDAS: dict[FaseProcessual, set[FaseProcessual]] = {
    FaseProcessual.DISTRIBUICAO: {
        FaseProcessual.CITACAO,
        FaseProcessual.INSTRUCAO,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.CITACAO: {
        FaseProcessual.INSTRUCAO,
        FaseProcessual.SUSPENSO,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.INSTRUCAO: {
        FaseProcessual.CONCLUSAO_SENTENCA,
        FaseProcessual.SUSPENSO,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.CONCLUSAO_SENTENCA: {
        FaseProcessual.RECURSAL,
        FaseProcessual.CUMPRIMENTO_SENTENCA,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.RECURSAL: {
        FaseProcessual.INSTRUCAO,  # Retorno por anulação / diligência
        FaseProcessual.CUMPRIMENTO_SENTENCA,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.CUMPRIMENTO_SENTENCA: {
        FaseProcessual.RECURSAL,  # Agravo de instrumento / impugnação
        FaseProcessual.SUSPENSO,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.SUSPENSO: {
        FaseProcessual.CITACAO,
        FaseProcessual.INSTRUCAO,
        FaseProcessual.RECURSAL,
        FaseProcessual.CUMPRIMENTO_SENTENCA,
        FaseProcessual.ARQUIVADO,
    },
    FaseProcessual.ARQUIVADO: {
        FaseProcessual.CUMPRIMENTO_SENTENCA,  # Desarquivamento para execução de saldo/custas
        FaseProcessual.INSTRUCAO,
    },
}


@dataclass
class Processo:
    """Representação de domínio para uma pasta processual."""

    numero_cnj: str
    cliente_id: uuid.UUID
    titulo: str
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    fase: FaseProcessual = FaseProcessual.DISTRIBUICAO
    data_distribuicao: date | None = None
    metadados: dict[str, Any] = field(default_factory=dict)
    criado_em: datetime = field(default_factory=lambda: datetime.now(UTC))
    atualizado_em: datetime = field(default_factory=lambda: datetime.now(UTC))

    def transitar_para(self, nova_fase: FaseProcessual) -> None:
        """Executa a transição da máquina de estados garantindo integridade de fluxo.

        Raises:
            InvalidProcessStateTransitionError: Caso o destino não conste no grafo permitido.
        """
        if nova_fase == self.fase:
            return

        destinos_permitidos = TRANSIÇÕES_VALIDAS.get(self.fase, set())
        if nova_fase not in destinos_permitidos:
            raise InvalidProcessStateTransitionError(
                current_state=self.fase.value,
                target_state=nova_fase.value,
            )

        self.fase = nova_fase
        self.atualizado_em = datetime.now(UTC)
