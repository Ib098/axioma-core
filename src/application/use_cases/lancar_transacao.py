"""Caso de uso: Registo de transação contábil sob partidas dobradas."""

import uuid
from typing import Protocol

from src.application.dtos.ledger_dto import (
    CriarTransacaoDTO,
    EntradaResponseDTO,
    TransacaoResponseDTO,
)
from src.domain.exceptions import InactiveAccountError
from src.domain.models.ledger import Conta, EntradaContabil, TransacaoContabil


class LedgerRepositoryProtocol(Protocol):
    """Porta de saída (Repository Protocol) para persistência contábil e auditoria."""

    async def obter_conta_por_id(self, conta_id: uuid.UUID) -> Conta | None: ...

    async def salvar_transacao(self, transacao: TransacaoContabil) -> TransacaoContabil: ...


class LancarTransacaoUseCase:
    """Valida a idoneidade das contas, assegura invariantes e persiste a transação."""

    def __init__(self, repository: LedgerRepositoryProtocol) -> None:
        self._repository = repository

    async def executar(self, dados: CriarTransacaoDTO) -> TransacaoResponseDTO:
        """Processa a transação garantindo equilíbrio e atividade das contas envolvidas.

        Raises:
            InactiveAccountError: Se qualquer uma das contas estiver inativa ou inexistente.
            LedgerImbalanceError: Se houver divergência entre soma de débitos e créditos.
        """
        entradas_dominio: list[EntradaContabil] = []

        # Validação de idoneidade das contas informadas
        for entrada_dto in dados.entradas:
            conta = await self._repository.obter_conta_por_id(entrada_dto.conta_id)
            if not conta or not conta.ativa:
                raise InactiveAccountError(account_id=str(entrada_dto.conta_id))

            entradas_dominio.append(
                EntradaContabil(
                    conta_id=entrada_dto.conta_id,
                    tipo=entrada_dto.tipo,
                    valor=entrada_dto.valor,
                )
            )

        # A instanciação da entidade valida o balanceamento estrito no __post_init__
        nova_transacao = TransacaoContabil(
            descricao=dados.descricao,
            referencia_id=dados.referencia_id,
            entradas=entradas_dominio,
        )

        transacao_salva = await self._repository.salvar_transacao(nova_transacao)

        return TransacaoResponseDTO(
            id=transacao_salva.id,
            descricao=transacao_salva.descricao,
            referencia_id=transacao_salva.referencia_id,
            data_hora=transacao_salva.data_hora,
            total_debitos=transacao_salva.total_debitos,
            total_creditos=transacao_salva.total_creditos,
            entradas=[
                EntradaResponseDTO(
                    id=e.id,
                    conta_id=e.conta_id,
                    tipo=e.tipo,
                    valor=e.valor,
                )
                for e in transacao_salva.entradas
            ],
        )
