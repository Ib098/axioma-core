"""Caso de uso: Calcular determinísticamente e vincular prazo a um processo existente."""

import uuid

from src.application.dtos.prazo_dto import (
    CriarPrazoProcessualDTO,
    PrazoProcessualResponseDTO,
)
from src.domain.exceptions import LegalDomainError
from src.domain.models.prazo import PrazoProcessual
from src.domain.services.calculador_prazo import CalculadorPrazo
from src.infrastructure.repositories.prazo_repository import PrazoRepository
from src.infrastructure.repositories.processo_repository import ProcessoRepository


class VincularPrazoProcessoUseCase:
    """Orquestra o cálculo formal e a gravação relacional do prazo."""

    def __init__(
        self,
        processo_repo: ProcessoRepository,
        prazo_repo: PrazoRepository,
    ) -> None:
        self._processo_repo = processo_repo
        self._prazo_repo = prazo_repo

    async def executar(
        self,
        processo_id: uuid.UUID,
        dados: CriarPrazoProcessualDTO,
    ) -> PrazoProcessualResponseDTO:
        processo = await self._processo_repo.obter_por_id(processo_id)
        if not processo:
            raise LegalDomainError(
                f"Processo com ID '{processo_id}' não localizado para vinculação de prazo.",
                {"processo_id": str(processo_id)},
            )

        resultado_calculo = CalculadorPrazo.calcular(
            data_base=dados.data_base,
            dias=dados.dias,
            tipo_comunicacao=dados.tipo_comunicacao,
            tipo_contagem=dados.tipo_contagem,
            suspensoes_especificas=dados.suspensoes_especificas,
        )

        novo_prazo = PrazoProcessual(
            processo_id=processo_id,
            descricao=dados.descricao,
            dias_totais=dados.dias,
            tipo_comunicacao=dados.tipo_comunicacao,
            tipo_contagem=dados.tipo_contagem,
            data_base=dados.data_base,
            data_publicacao=resultado_calculo.data_publicacao,
            data_inicio_contagem=resultado_calculo.data_inicio_contagem,
            data_vencimento=resultado_calculo.data_vencimento,
        )

        prazo_salvo = await self._prazo_repo.salvar(novo_prazo)
        return PrazoProcessualResponseDTO.model_validate(prazo_salvo)
