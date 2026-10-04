"""Rotas HTTP para contagem e simulação de prazos processuais (CPC/2015)."""

from fastapi import APIRouter, Depends, status

from src.api.dependencies import get_calcular_prazo_use_case
from src.application.dtos.prazo_dto import (
    CalcularPrazoInputDTO,
    ResultadoPrazoOutputDTO,
)
from src.application.use_cases.calcular_prazo import CalcularPrazoUseCase

router = APIRouter(prefix="/prazos", tags=["Prazos Processuais (CPC/2015)"])


@router.post(
    "/calcular",
    response_model=ResultadoPrazoOutputDTO,
    status_code=status.HTTP_200_OK,
    summary="Calcular prazo processual com memorial analítico",
)
async def calcular_prazo_processual(
    dados: CalcularPrazoInputDTO,
    use_case: CalcularPrazoUseCase = Depends(get_calcular_prazo_use_case),
) -> ResultadoPrazoOutputDTO:
    """Calcula o termo final (dies ad quem) e gera memorial dia a dia conforme o CPC/2015."""
    return use_case.executar(dados)
