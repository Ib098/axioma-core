"""Rotas HTTP para operações processuais e esteira de controladoria."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import (
    get_processo_repository,
    get_registar_processo_use_case,
)
from src.application.dtos.processo_dto import (
    AtualizarFaseProcessoDTO,
    CriarProcessoDTO,
    ProcessoResponseDTO,
)
from src.application.use_cases.registar_processo import RegistarProcessoUseCase
from src.domain.services.validador_cnj import ValidadorCNJ
from src.infrastructure.repositories.processo_repository import ProcessoRepository

router = APIRouter(prefix="/processos", tags=["Processos Judiciais"])


@router.post(
    "/",
    response_model=ProcessoResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nova pasta processual",
)
async def registrar_processo(
    dados: CriarProcessoDTO,
    use_case: RegistarProcessoUseCase = Depends(get_registar_processo_use_case),
) -> ProcessoResponseDTO:
    """Abre uma nova pasta processual validando determinismo da numeração CNJ."""
    return await use_case.executar(dados)


@router.get(
    "/{processo_id}",
    response_model=ProcessoResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Buscar processo por ID",
)
async def obter_processo_por_id(
    processo_id: uuid.UUID,
    repo: ProcessoRepository = Depends(get_processo_repository),
) -> ProcessoResponseDTO:
    """Recupera o registro processual por sua chave primária UUID."""
    processo = await repo.obter_por_id(processo_id)
    if not processo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processo com ID '{processo_id}' não foi localizado.",
        )
    return ProcessoResponseDTO.model_validate(processo)


@router.get(
    "/cnj/{numero_cnj}",
    response_model=ProcessoResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Buscar processo por número CNJ",
)
async def obter_processo_por_cnj(
    numero_cnj: str,
    repo: ProcessoRepository = Depends(get_processo_repository),
) -> ProcessoResponseDTO:
    """Busca o processo pelo número canônico ou pelos 20 dígitos contínuos."""
    dados_cnj = ValidadorCNJ.validar(numero_cnj)
    processo = await repo.obter_por_cnj(dados_cnj.formatado)
    if not processo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processo com CNJ '{dados_cnj.formatado}' não foi localizado.",
        )
    return ProcessoResponseDTO.model_validate(processo)


@router.patch(
    "/{processo_id}/fase",
    response_model=ProcessoResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Avançar ou alterar fase processual",
)
async def atualizar_fase_processual(
    processo_id: uuid.UUID,
    payload: AtualizarFaseProcessoDTO,
    repo: ProcessoRepository = Depends(get_processo_repository),
) -> ProcessoResponseDTO:
    """Transita a fase do processo respeitando o grafo finito de estados permitidos."""
    processo = await repo.obter_por_id(processo_id)
    if not processo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processo com ID '{processo_id}' não foi localizado.",
        )

    processo.transitar_para(payload.nova_fase)
    processo_atualizado = await repo.salvar(processo)
    return ProcessoResponseDTO.model_validate(processo_atualizado)
