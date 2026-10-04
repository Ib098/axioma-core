"""Caso de uso: Baixa de cumprimento de prazo e aferição de tempestividade."""

import uuid

from src.application.dtos.prazo_dto import CumprirPrazoDTO, PrazoProcessualResponseDTO
from src.domain.exceptions import LegalDomainError
from src.infrastructure.repositories.prazo_repository import PrazoRepository


class CumprirPrazoUseCase:
    """Aplica o protocolo de cumprimento na máquina de estados do prazo."""

    def __init__(self, prazo_repo: PrazoRepository) -> None:
        self._prazo_repo = prazo_repo

    async def executar(
        self,
        prazo_id: uuid.UUID,
        dados: CumprirPrazoDTO,
    ) -> PrazoProcessualResponseDTO:
        prazo = await self._prazo_repo.obter_por_id(prazo_id)
        if not prazo:
            raise LegalDomainError(
                f"Prazo com ID '{prazo_id}' não localizado.",
                {"prazo_id": str(prazo_id)},
            )

        prazo.cumprir(
            data_cumprimento=dados.data_cumprimento,
            observacao=dados.observacao,
        )

        prazo_salvo = await self._prazo_repo.salvar(prazo)
        return PrazoProcessualResponseDTO.model_validate(prazo_salvo)
