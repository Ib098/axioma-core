"""Exceções de domínio estruturadas para o motor Axioma.

Todas as exceções derivam de AxiomaDomainError para garantir o isolamento
completo da camada de domínio em relação a frameworks web (FastAPI) ou ORMs.
"""

from decimal import Decimal
from typing import Any


class AxiomaDomainError(Exception):
    """Exceção base para todas as violações de regras e invariantes de negócio."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


# =========================================================================
# Domínio Jurídico & Processual
# =========================================================================


class LegalDomainError(AxiomaDomainError):
    """Exceção base para inconsistências no contexto processual."""


class CNJFormatError(LegalDomainError):
    """Lançada quando a numeração não obedece à máscara formal NNNNNNN-DD.AAAA.J.TR.OOOO."""

    def __init__(self, cnj_raw: str, reason: str) -> None:
        super().__init__(
            f"Formato CNJ inválido para '{cnj_raw}': {reason}",
            {"cnj_raw": cnj_raw, "reason": reason},
        )


class CNJCheckDigitError(LegalDomainError):
    """Lançada quando o dígito verificador calculado diverge do dígito informado."""

    def __init__(self, cnj: str, expected_digit: str, actual_digit: str) -> None:
        super().__init__(
            f"Dígito verificador CNJ inválido para '{cnj}'. Esperado: '{expected_digit}', Obtido: '{actual_digit}'.",
            {
                "cnj": cnj,
                "expected_digit": expected_digit,
                "actual_digit": actual_digit,
            },
        )


class InvalidProcessStateTransitionError(LegalDomainError):
    """Lançada quando ocorre uma transição ilegal na máquina de estados do processo."""

    def __init__(self, current_state: str, target_state: str) -> None:
        super().__init__(
            f"Transição de estado inválida: de '{current_state}' para '{target_state}'.",
            {"current_state": current_state, "target_state": target_state},
        )


# =========================================================================
# Domínio de Prazos Processuais (CPC/2015)
# =========================================================================


class DeadlineDomainError(LegalDomainError):
    """Exceção base para inconsistências no cômputo e gestão de prazos forenses."""


class InvalidDeadlineDaysError(DeadlineDomainError):
    """Lançada quando a quantidade de dias para o prazo é inferior ou igual a zero."""

    def __init__(self, dias: int) -> None:
        super().__init__(
            f"A quantidade de dias do prazo deve ser estritamente positiva. Fornecido: {dias}.",
            {"dias": dias},
        )


class InvalidDateRangeError(DeadlineDomainError):
    """Lançada quando há inconsistência na cronologia temporal informada."""

    def __init__(self, data_inicio: str, data_fim: str) -> None:
        super().__init__(
            f"A data inicial '{data_inicio}' não pode ser posterior à data final '{data_fim}'.",
            {"data_inicio": data_inicio, "data_fim": data_fim},
        )


class InvalidDeadlineStateTransitionError(DeadlineDomainError):
    """Lançada quando a transição de status do prazo viola as regras da máquina de estados."""

    def __init__(self, current_status: str, target_status: str) -> None:
        super().__init__(
            f"Transição de status de prazo inválida: de '{current_status}' para '{target_status}'.",
            {"current_status": current_status, "target_status": target_status},
        )


class DeadlineAlreadyCompletedError(DeadlineDomainError):
    """Lançada ao tentar alterar ou cumprir um prazo que já se encontra baixado."""

    def __init__(self, prazo_id: str, status: str) -> None:
        super().__init__(
            f"O prazo '{prazo_id}' já se encontra encerrado com status '{status}'.",
            {"prazo_id": prazo_id, "status": status},
        )


# =========================================================================
# Domínio Financeiro & Livro-Razão (Partidas Dobradas)
# =========================================================================


class FinancialDomainError(AxiomaDomainError):
    """Exceção base para violações de invariantes contábeis."""


class LedgerImbalanceError(FinancialDomainError):
    """Lançada quando uma transação viola o princípio de partidas dobradas (Débitos != Créditos)."""

    def __init__(self, total_debits: Decimal, total_credits: Decimal) -> None:
        difference = total_debits - total_credits
        super().__init__(
            f"Transação desbalanceada no razão contábil. Débitos: {total_debits}, Créditos: {total_credits}, Diferença: {difference}.",
            {
                "total_debits": str(total_debits),
                "total_credits": str(total_credits),
                "difference": str(difference),
            },
        )


class NonPositiveAmountError(FinancialDomainError):
    """Lançada quando uma entrada contábil possui valor monetário menor ou igual a zero."""

    def __init__(self, amount: Decimal) -> None:
        super().__init__(
            f"O valor de um lançamento contábil deve ser estritamente positivo. Fornecido: {amount}.",
            {"amount": str(amount)},
        )


class PrecisionError(FinancialDomainError):
    """Lançada quando um valor monetário excede o limite estrito de precisão decimal permitido."""

    def __init__(self, amount: Decimal, max_decimals: int = 2) -> None:
        super().__init__(
            f"O valor {amount} excede o limite máximo permitido de {max_decimals} casas decimais.",
            {"amount": str(amount), "max_decimals": max_decimals},
        )


class InactiveAccountError(FinancialDomainError):
    """Lançada na tentativa de registrar lançamentos em contas inativas ou bloqueadas."""

    def __init__(self, account_id: str) -> None:
        super().__init__(
            f"A conta contábil '{account_id}' está inativa ou bloqueada para novas movimentações.",
            {"account_id": account_id},
        )
