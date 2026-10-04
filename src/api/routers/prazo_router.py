"""Rotas HTTP para contagem, gestão e ciclo de vida de prazos processuais."""

import uuid

from fastapi import APIRouter, Depends, status

from src.api.dependencies import (
    get_calcular_prazo_use_case,
    get_cumprir_prazo_use_case,
    get_prazo_repository,
    get_vincular_prazo_use_case,
)
from src.application.dtos.prazo_dto import (
    CalcularPrazoInputDTO,
    CriarPrazoProcessualDTO,
    CumprirPrazoDTO,
    PrazoProcessualResponseDTO,
    ResultadoPrazoOutputDTO,
)
from src.application.use_cases.calcular_prazo import CalcularPrazoUseCase
from src.application.use_cases.cumprir_prazo import CumprirPrazoUseCase
from src.application.use_cases.vincular_prazo_processo import (
    VincularPrazoProcessoUseCase,
)
from src.infrastructure.repositories.prazo_repository import PrazoRepository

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


@router.post(
    "/processos/{processo_id}",
    response_model=PrazoProcessualResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Vincular novo prazo a um processo",
)
async def vincular_prazo(
    processo_id: uuid.UUID,
    dados: CriarPrazoProcessualDTO,
    use_case: VincularPrazoProcessoUseCase = Depends(get_vincular_prazo_use_case),
) -> PrazoProcessualResponseDTO:
    """Calcula determinísticamente a data fatal e persiste o prazo associado à pasta processual."""
    return await use_case.executar(processo_id, dados)


@router.patch(
    "/{prazo_id}/cumprir",
    response_model=PrazoProcessualResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Baixar cumprimento de prazo",
)
async def cumprir_prazo(
    prazo_id: uuid.UUID,
    dados: CumprirPrazoDTO,
    use_case: CumprirPrazoUseCase = Depends(get_cumprir_prazo_use_case),
) -> PrazoProcessualResponseDTO:
    """Transita o prazo avaliando tempestividade contra o dies ad quem."""
    return await use_case.executar(prazo_id, dados)


@router.get(
    "/processos/{processo_id}",
    response_model=list[PrazoProcessualResponseDTO],
    status_code=status.HTTP_200_OK,
    summary="Listar prazos vinculados a um processo",
)
async def listar_prazos_processo(
    processo_id: uuid.UUID,
    repo: PrazoRepository = Depends(get_prazo_repository),
) -> list[PrazoProcessualResponseDTO]:
    """Lista todos os prazos do processo em ordem cronológica de vencimento."""
    prazos = await repo.listar_por_processo(processo_id)
    return [PrazoProcessualResponseDTO.model_validate(p) for p in prazos]
