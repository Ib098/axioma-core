"""Caso de uso: Registo e abertura de nova pasta processual."""

import uuid
from typing import Protocol

from src.application.dtos.processo_dto import CriarProcessoDTO, ProcessoResponseDTO
from src.domain.exceptions import LegalDomainError
from src.domain.models.processo import Processo


class ProcessoRepositoryProtocol(Protocol):
    """Porta de saída (Repository Protocol) para persistência de processos."""

    async def salvar(self, processo: Processo) -> Processo: ...

    async def obter_por_cnj(self, numero_cnj: str) -> Processo | None: ...

    async def obter_por_id(self, processo_id: uuid.UUID) -> Processo | None: ...


class RegistarProcessoUseCase:
    """Orquestra a criação, verificação de duplicidade e persistência de processos."""

    def __init__(self, repository: ProcessoRepositoryProtocol) -> None:
        self._repository = repository

    async def executar(self, dados: CriarProcessoDTO) -> ProcessoResponseDTO:
        """Executa a abertura de pasta processual.

        Raises:
            LegalDomainError: Caso o número CNJ já se encontre registado no sistema.
        """
        processo_existente = await self._repository.obter_por_cnj(dados.numero_cnj)
        if processo_existente:
            raise LegalDomainError(
                f"Processo com o número CNJ '{dados.numero_cnj}' já se encontra registado.",
                {
                    "numero_cnj": dados.numero_cnj,
                    "processo_existente_id": str(processo_existente.id),
                },
            )

        novo_processo = Processo(
            numero_cnj=dados.numero_cnj,
            cliente_id=dados.cliente_id,
            titulo=dados.titulo,
            data_distribuicao=dados.data_distribuicao,
            metadados=dados.metadados,
        )

        processo_salvo = await self._repository.salvar(novo_processo)

        return ProcessoResponseDTO(
            id=processo_salvo.id,
            numero_cnj=processo_salvo.numero_cnj,
            cliente_id=processo_salvo.cliente_id,
            titulo=processo_salvo.titulo,
            fase=processo_salvo.fase,
            data_distribuicao=processo_salvo.data_distribuicao,
            metadados=processo_salvo.metadados,
            criado_em=processo_salvo.criado_em,
            atualizado_em=processo_salvo.atualizado_em,
        )
