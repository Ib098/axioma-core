"""Caso de uso: Cálculo e auditoria de prazos processuais (CPC/2015)."""

from src.application.dtos.prazo_dto import (
    CalcularPrazoInputDTO,
    DiaMemorialDTO,
    ResultadoPrazoOutputDTO,
)
from src.domain.services.calculador_prazo import CalculadorPrazo


class CalcularPrazoUseCase:
    """Orquestra a contagem de prazo processual com geração de memorial analítico."""

    @staticmethod
    def executar(dados: CalcularPrazoInputDTO) -> ResultadoPrazoOutputDTO:
        """Executa a apuração formal do termo final (dies ad quem)."""
        resultado = CalculadorPrazo.calcular(
            data_base=dados.data_base,
            dias=dados.dias,
            tipo_comunicacao=dados.tipo_comunicacao,
            tipo_contagem=dados.tipo_contagem,
            suspensoes_especificas=dados.suspensoes_especificas,
        )

        memorial_dto = [
            DiaMemorialDTO(
                data=item.data,
                numero_dia_util=item.numero_dia_util,
                util=item.util,
                motivo_inutilidade=item.motivo_inutilidade,
            )
            for item in resultado.memorial
        ]

        return ResultadoPrazoOutputDTO(
            dias_totais=resultado.dias_totais,
            tipo_contagem=resultado.tipo_contagem,
            tipo_comunicacao=resultado.tipo_comunicacao,
            data_disponibilizacao=resultado.data_disponibilizacao,
            data_publicacao=resultado.data_publicacao,
            data_inicio_contagem=resultado.data_inicio_contagem,
            data_primeiro_dia_util=resultado.data_primeiro_dia_util,
            data_vencimento=resultado.data_vencimento,
            memorial=memorial_dto,
        )
