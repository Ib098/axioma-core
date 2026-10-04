"""Rotas HTTP para o motor financeiro e livro-razão de partidas dobradas."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import (
    get_lancar_transacao_use_case,
    get_ledger_repository,
)
from src.application.dtos.ledger_dto import (
    ContaResponseDTO,
    CriarContaDTO,
    CriarTransacaoDTO,
    TransacaoResponseDTO,
)
from src.application.use_cases.lancar_transacao import LancarTransacaoUseCase
from src.domain.models.ledger import Conta
from src.infrastructure.repositories.ledger_repository import LedgerRepository

router = APIRouter(prefix="/ledger", tags=["Livro-Razão & Finanças Jurídicas"])


@router.post(
    "/contas",
    response_model=ContaResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar conta contábil no plano analítico",
)
async def criar_conta_contabil(
    dados: CriarContaDTO,
    repo: LedgerRepository = Depends(get_ledger_repository),
) -> ContaResponseDTO:
    """Abre uma nova conta patrimonial ou de resultado (ex.: 1.1.01.001 - Banco Itaú)."""
    existente = await repo.obter_conta_por_codigo(dados.codigo)
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Conta contábil com o código '{dados.codigo}' já existe no plano.",
        )

    nova_conta = Conta(
        codigo=dados.codigo,
        nome=dados.nome,
        natureza=dados.natureza,
    )
    conta_salva = await repo.salvar_conta(nova_conta)
    return ContaResponseDTO.model_validate(conta_salva)


@router.get(
    "/contas/{conta_id}",
    response_model=ContaResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Buscar conta contábil por ID",
)
async def obter_conta_por_id(
    conta_id: uuid.UUID,
    repo: LedgerRepository = Depends(get_ledger_repository),
) -> ContaResponseDTO:
    """Recupera metadados e status da conta contábil cadastrada."""
    conta = await repo.obter_conta_por_id(conta_id)
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta contábil com ID '{conta_id}' não localizada.",
        )
    return ContaResponseDTO.model_validate(conta)


@router.post(
    "/transacoes",
    response_model=TransacaoResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar transação atômica em partidas dobradas",
)
async def lancar_transacao_contabil(
    dados: CriarTransacaoDTO,
    use_case: LancarTransacaoUseCase = Depends(get_lancar_transacao_use_case),
) -> TransacaoResponseDTO:
    """Registra uma transação fechada validando se sum(Débitos) == sum(Créditos)."""
    return await use_case.executar(dados)
