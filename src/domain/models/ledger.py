"""Motor de partidas dobradas (Double-Entry Bookkeeping)."""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from src.domain.exceptions import (
    LedgerImbalanceError,
    NonPositiveAmountError,
    PrecisionError,
)


class TipoNaturezaConta(StrEnum):
    """Natureza contábil segundo a estrutura de plano de contas."""

    ATIVO = "ATIVO"
    PASSIVO = "PASSIVO"
    PATRIMONIO_LIQUIDO = "PATRIMONIO_LIQUIDO"
    RECEITA = "RECEITA"
    DESPESA = "DESPESA"


class TipoOperacao(StrEnum):
    """Operação elementar de débito ou crédito."""

    DEBITO = "DEBITO"
    CREDITO = "CREDITO"


@dataclass(frozen=True)
class Conta:
    """Conta contábil pertencente ao plano analítico do escritório."""

    codigo: str
    nome: str
    natureza: TipoNaturezaConta
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    ativa: bool = True


@dataclass(frozen=True)
class EntradaContabil:
    """Lançamento individual (perna de débito ou crédito) de uma transação.

    Invariantes:
    1. O valor monetário deve ser estritamente superior a zero.
    2. O valor monetário não pode exceder duas casas decimais de precisão.
    """

    conta_id: uuid.UUID
    tipo: TipoOperacao
    valor: Decimal
    id: uuid.UUID = field(default_factory=uuid.uuid4)

    def __post_init__(self) -> None:
        if self.valor <= Decimal("0"):
            raise NonPositiveAmountError(self.valor)

        exp = self.valor.as_tuple().exponent
        if not isinstance(exp, int) or exp < -2:
            raise PrecisionError(self.valor, max_decimals=2)


@dataclass
class TransacaoContabil:
    """Transação fechada regida pelo princípio fundamental de partidas dobradas.

    Invariantes:
    1. A transação deve conter pelo menos duas entradas.
    2. A soma de todos os débitos deve ser estritamente igual à soma de todos os créditos.
    """

    descricao: str
    entradas: list[EntradaContabil]
    referencia_id: str | None = None
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    data_hora: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self.validar_balanceamento()

    def validar_balanceamento(self) -> None:
        """Garante a igualdade estrita: sum(Débitos) == sum(Créditos)."""
        if len(self.entradas) < 2:
            raise LedgerImbalanceError(
                total_debits=self.total_debitos,
                total_credits=self.total_creditos,
            )

        total_deb = self.total_debitos
        total_cred = self.total_creditos

        if total_deb != total_cred:
            raise LedgerImbalanceError(
                total_debits=total_deb,
                total_credits=total_cred,
            )

    @property
    def total_debitos(self) -> Decimal:
        """Calcula o somatório de todos os débitos da transação."""
        return sum(
            (e.valor for e in self.entradas if e.tipo == TipoOperacao.DEBITO),
            start=Decimal("0.00"),
        )

    @property
    def total_creditos(self) -> Decimal:
        """Calcula o somatório de todos os créditos da transação."""
        return sum(
            (e.valor for e in self.entradas if e.tipo == TipoOperacao.CREDITO),
            start=Decimal("0.00"),
        )
