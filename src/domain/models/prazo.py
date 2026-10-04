"""Entidades, Value Objects e máquina de estados para gestão determinística de prazos processuais."""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum

from src.domain.exceptions import (
    InvalidDeadlineDaysError,
    InvalidDeadlineStateTransitionError,
)


class TipoContagem(StrEnum):
    """Regra de cômputo temporal."""

    DIAS_UTEIS = "DIAS_UTEIS"  # Regra geral do CPC/2015 (Art. 219)
    DIAS_CORRIDOS = "DIAS_CORRIDOS"  # Prazos decadenciais ou normas materiais específicas


class TipoComunicacao(StrEnum):
    """Forma de comunicação dos atos processuais (Art. 224 do CPC/2015)."""

    DJE = "DJE"  # Diário da Justiça Eletrônico (aplica §§ 2º e 3º)
    INTIMACAO_ELETRONICA = "INTIMACAO_ELETRONICA"  # Ciência direta via portal/sistema
    INTIMACAO_PESSOAL = "INTIMACAO_PESSOAL"  # Mandado, carta precatória, audiência


class MotivoDiaNaoUtil(StrEnum):
    """Classificação exaustiva de impedimentos ao cômputo do prazo forense."""

    FIM_DE_SEMANA = "FIM_DE_SEMANA"
    FERIADO_NACIONAL = "FERIADO_NACIONAL"
    FERIADO_REGIMENTAL = "FERIADO_REGIMENTAL"
    RECESSO_FORENSE = "RECESSO_FORENSE"  # Art. 220 do CPC (20/dez a 20/jan)
    SUSPENSAO_LOCAL = "SUSPENSAO_LOCAL"  # Portarias, decretos municipais/estaduais


class StatusPrazo(StrEnum):
    """Estados do ciclo de vida e aferição de tempestividade do prazo processual."""

    PENDENTE = "PENDENTE"
    CUMPRIDO_TEMPESTIVO = "CUMPRIDO_TEMPESTIVO"
    CUMPRIDO_INTEMPESTIVO = "CUMPRIDO_INTEMPESTIVO"
    EXPIRADO = "EXPIRADO"
    CANCELADO = "CANCELADO"


@dataclass(frozen=True)
class Feriado:
    """Representação de um dia com ausência de expediente forense."""

    data: date
    descricao: str
    motivo: MotivoDiaNaoUtil


@dataclass(frozen=True)
class DiaMemorial:
    """Registro individual de um dia no memorial analítico de auditoria do prazo."""

    data: date
    numero_dia_util: int | None  # 1..N quando computado; None se não computado
    util: bool
    motivo_inutilidade: str | None


@dataclass(frozen=True)
class ResultadoContagemPrazo:
    """Resultado imutável e auditável da contagem formal de prazo processual."""

    dias_totais: int
    tipo_contagem: TipoContagem
    tipo_comunicacao: TipoComunicacao
    data_disponibilizacao: date | None
    data_publicacao: date
    data_inicio_contagem: date  # Dies a quo (excluído do cômputo)
    data_primeiro_dia_util: date  # Primeiro dia efetivamente contado (dia 1)
    data_vencimento: date  # Dies ad quem (incluído no cômputo / protraído se necessário)
    memorial: tuple[DiaMemorial, ...]


@dataclass
class PrazoProcessual:
    """Entidade agregada para controle do ciclo de vida e tempestividade de um prazo judicial."""

    processo_id: uuid.UUID
    descricao: str
    dias_totais: int
    tipo_comunicacao: TipoComunicacao
    tipo_contagem: TipoContagem
    data_base: date
    data_publicacao: date
    data_inicio_contagem: date
    data_vencimento: date
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    status: StatusPrazo = StatusPrazo.PENDENTE
    data_cumprimento: date | None = None
    observacao_cumprimento: str | None = None
    criado_em: datetime = field(default_factory=lambda: datetime.now(UTC))
    atualizado_em: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if self.dias_totais <= 0:
            raise InvalidDeadlineDaysError(self.dias_totais)

    def cumprir(self, data_cumprimento: date, observacao: str | None = None) -> None:
        """Registra o protocolo/cumprimento do ato avaliando a tempestividade frente ao vencimento."""
        if self.status not in (StatusPrazo.PENDENTE, StatusPrazo.EXPIRADO):
            raise InvalidDeadlineStateTransitionError(
                current_status=self.status.value,
                target_status="CUMPRIDO",
            )

        self.data_cumprimento = data_cumprimento
        self.observacao_cumprimento = observacao
        self.atualizado_em = datetime.now(UTC)

        if data_cumprimento <= self.data_vencimento:
            self.status = StatusPrazo.CUMPRIDO_TEMPESTIVO
        else:
            self.status = StatusPrazo.CUMPRIDO_INTEMPESTIVO

    def cancelar(self, motivo: str | None = None) -> None:
        """Inativa formalmente o prazo devido a acordo, perda de objeto ou decisão superveniente."""
        if self.status != StatusPrazo.PENDENTE:
            raise InvalidDeadlineStateTransitionError(
                current_status=self.status.value,
                target_status=StatusPrazo.CANCELADO.value,
            )

        self.status = StatusPrazo.CANCELADO
        self.observacao_cumprimento = motivo
        self.atualizado_em = datetime.now(UTC)

    def avaliar_expiracao(self, data_referencia: date) -> None:
        """Atualiza o estado para EXPIRADO se a data informada ultrapassou o dies ad quem."""
        if self.status == StatusPrazo.PENDENTE and data_referencia > self.data_vencimento:
            self.status = StatusPrazo.EXPIRADO
            self.atualizado_em = datetime.now(UTC)
