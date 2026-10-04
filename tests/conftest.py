"""Configurações globais e fixtures compartilhadas do Pytest."""

import uuid

import pytest

from src.domain.models.ledger import Conta, TipoNaturezaConta
from src.domain.services.validador_cnj import ValidadorCNJ


@pytest.fixture
def conta_banco_ativo() -> Conta:
    """Conta de Ativo Circulante (Banco / Caixa Operacional)."""
    return Conta(
        id=uuid.uuid4(),
        codigo="1.1.01.001",
        nome="Banco Itaú - Conta Movimento",
        natureza=TipoNaturezaConta.ATIVO,
        ativa=True,
    )


@pytest.fixture
def conta_receita_honorarios() -> Conta:
    """Conta de Resultado / Receita Operacional (Honorários Contratuais)."""
    return Conta(
        id=uuid.uuid4(),
        codigo="3.1.01.001",
        nome="Receita de Honorários Advocatícios",
        natureza=TipoNaturezaConta.RECEITA,
        ativa=True,
    )


@pytest.fixture
def conta_passivo_repasses() -> Conta:
    """Conta de Passivo Circulante (Valores de Terceiros a Repassar / Alvarás)."""
    return Conta(
        id=uuid.uuid4(),
        codigo="2.1.03.001",
        nome="Valores Judiciais a Repassar a Clientes",
        natureza=TipoNaturezaConta.PASSIVO,
        ativa=True,
    )


@pytest.fixture
def cnj_valido_padrao() -> str:
    """Gera dinamicamente um CNJ canônico matematicamente consistente."""
    sequencial = "0000000"
    ano = 2024
    segmento = 8
    tribunal = 10
    origem = 1
    digito = ValidadorCNJ.calcular_digito_verificador(
        sequencial=sequencial,
        ano=ano,
        segmento_justica=segmento,
        tribunal=tribunal,
        origem=origem,
    )
    return f"{sequencial}-{digito}.{ano}.{segmento}.{tribunal:02d}.{origem:04d}"
