"""Testes unitários determinísticos para o motor contábil de partidas dobradas."""

import uuid
from decimal import Decimal

import pytest

from src.domain.exceptions import (
    LedgerImbalanceError,
    NonPositiveAmountError,
    PrecisionError,
)
from src.domain.models.ledger import (
    EntradaContabil,
    TipoOperacao,
    TransacaoContabil,
)


@pytest.mark.unit
class TestLedgerMotor:
    """Validação das invariantes de partidas dobradas e precisão monetária."""

    def test_criar_entrada_contabil_valida(self) -> None:
        """Instanciação válida com precisão exata de duas casas decimais."""
        conta_id = uuid.uuid4()
        entrada = EntradaContabil(
            conta_id=conta_id,
            tipo=TipoOperacao.DEBITO,
            valor=Decimal("1500.50"),
        )
        assert entrada.valor == Decimal("1500.50")
        assert entrada.tipo == TipoOperacao.DEBITO

    @pytest.mark.parametrize("valor_invalido", [Decimal("0.00"), Decimal("-10.00")])
    def test_rejeitar_entrada_com_valor_nao_positivo(self, valor_invalido: Decimal) -> None:
        """Entradas contábeis devem ser estritamente superiores a zero."""
        with pytest.raises(NonPositiveAmountError):
            EntradaContabil(
                conta_id=uuid.uuid4(),
                tipo=TipoOperacao.CREDITO,
                valor=valor_invalido,
            )

    def test_rejeitar_entrada_com_precisao_excessiva(self) -> None:
        """Impede frações monetárias inferiores a centavos (ex: 3 casas decimais)."""
        with pytest.raises(PrecisionError):
            EntradaContabil(
                conta_id=uuid.uuid4(),
                tipo=TipoOperacao.DEBITO,
                valor=Decimal("100.555"),
            )

    def test_transacao_simples_balanceada_sucesso(self) -> None:
        """Operação elementar 1:1 onde sum(Débitos) == sum(Créditos)."""
        conta_banco = uuid.uuid4()
        conta_receita = uuid.uuid4()
        valor = Decimal("2500.00")

        transacao = TransacaoContabil(
            descricao="Recebimento de honorários contratuais",
            entradas=[
                EntradaContabil(conta_id=conta_banco, tipo=TipoOperacao.DEBITO, valor=valor),
                EntradaContabil(conta_id=conta_receita, tipo=TipoOperacao.CREDITO, valor=valor),
            ],
        )

        assert transacao.total_debitos == Decimal("2500.00")
        assert transacao.total_creditos == Decimal("2500.00")
        assert transacao.total_debitos == transacao.total_creditos

    def test_transacao_complexa_multiplas_pernas_balanceada(self) -> None:
        """Operação 1:N (Ex: Levantamento de alvará com retenção e repasse líquido)."""
        conta_banco = uuid.uuid4()
        conta_honorarios = uuid.uuid4()
        conta_cliente = uuid.uuid4()

        # Entrada total no banco: 10.000,00
        # Honorários da banca: 3.000,00
        # Repasse ao constituinte: 7.000,00
        transacao = TransacaoContabil(
            descricao="Levantamento de RPV/Alvará com retenção contratual",
            entradas=[
                EntradaContabil(
                    conta_id=conta_banco,
                    tipo=TipoOperacao.DEBITO,
                    valor=Decimal("10000.00"),
                ),
                EntradaContabil(
                    conta_id=conta_honorarios,
                    tipo=TipoOperacao.CREDITO,
                    valor=Decimal("3000.00"),
                ),
                EntradaContabil(
                    conta_id=conta_cliente,
                    tipo=TipoOperacao.CREDITO,
                    valor=Decimal("7000.00"),
                ),
            ],
        )

        assert transacao.total_debitos == Decimal("10000.00")
        assert transacao.total_creditos == Decimal("10000.00")

    def test_rejeitar_transacao_desbalanceada(self) -> None:
        """Rejeita transação com quebra de equilíbrio transacional."""
        with pytest.raises(LedgerImbalanceError) as exc_info:
            TransacaoContabil(
                descricao="Tentativa de lançamento desbalanceado",
                entradas=[
                    EntradaContabil(
                        conta_id=uuid.uuid4(),
                        tipo=TipoOperacao.DEBITO,
                        valor=Decimal("1000.00"),
                    ),
                    EntradaContabil(
                        conta_id=uuid.uuid4(),
                        tipo=TipoOperacao.CREDITO,
                        valor=Decimal("950.00"),
                    ),
                ],
            )

        assert exc_info.value.details["total_debits"] == "1000.00"
        assert exc_info.value.details["total_credits"] == "950.00"
        assert exc_info.value.details["difference"] == "50.00"

    def test_rejeitar_transacao_com_menos_de_duas_entradas(self) -> None:
        """Toda transação em partidas dobradas exige no mínimo duas pernas."""
        with pytest.raises(LedgerImbalanceError):
            TransacaoContabil(
                descricao="Transação de perna única",
                entradas=[
                    EntradaContabil(
                        conta_id=uuid.uuid4(),
                        tipo=TipoOperacao.DEBITO,
                        valor=Decimal("100.00"),
                    ),
                ],
            )
