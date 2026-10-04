"""Entidades e Value Objects para contagem determinística de prazos processuais."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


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
