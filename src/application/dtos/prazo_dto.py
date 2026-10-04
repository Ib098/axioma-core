"""DTOs de entrada e saída para contagem e auditoria de prazos processuais."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from src.domain.models.prazo import TipoComunicacao, TipoContagem


class CalcularPrazoInputDTO(BaseModel):
    """Payload para solicitação de cálculo de prazo forense."""

    data_base: date = Field(
        ...,
        description="Data do evento comunicacional (disponibilização no DJe ou intimação direta)",
        examples=["2026-10-05"],
    )
    dias: int = Field(
        ...,
        gt=0,
        description="Quantidade líquida de dias do prazo processual",
        examples=[15],
    )
    tipo_comunicacao: TipoComunicacao = Field(
        default=TipoComunicacao.DJE,
        description="Meio de comunicação oficial do ato (DJE, INTIMACAO_ELETRONICA, INTIMACAO_PESSOAL)",
    )
    tipo_contagem: TipoContagem = Field(
        default=TipoContagem.DIAS_UTEIS,
        description="Regra de contagem temporal (DIAS_UTEIS segundo Art. 219 do CPC ou DIAS_CORRIDOS)",
    )
    suspensoes_especificas: dict[date, str] = Field(
        default_factory=dict,
        description="Feriados locais ou suspensões pontuais do tribunal {data: motivo}",
        examples=[{"2026-10-15": "Dia do Professor / Portaria TJMA 123/2026"}],
    )


class DiaMemorialDTO(BaseModel):
    """Registro individual de cada dia no memorial cronológico de cálculo."""

    model_config = ConfigDict(from_attributes=True)

    data: date
    numero_dia_util: int | None
    util: bool
    motivo_inutilidade: str | None


class ResultadoPrazoOutputDTO(BaseModel):
    """Contrato formal de saída contendo datas-chave e memorial de auditoria."""

    model_config = ConfigDict(from_attributes=True)

    dias_totais: int
    tipo_contagem: TipoContagem
    tipo_comunicacao: TipoComunicacao
    data_disponibilizacao: date | None
    data_publicacao: date
    data_inicio_contagem: date
    data_primeiro_dia_util: date
    data_vencimento: date
    memorial: list[DiaMemorialDTO]
