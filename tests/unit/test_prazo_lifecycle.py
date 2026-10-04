"""Testes unitários para a máquina de estados e tempestividade de PrazoProcessual."""

import uuid
from datetime import date

import pytest

from src.domain.exceptions import (
    InvalidDeadlineDaysError,
    InvalidDeadlineStateTransitionError,
)
from src.domain.models.prazo import (
    PrazoProcessual,
    StatusPrazo,
    TipoComunicacao,
    TipoContagem,
)


@pytest.mark.unit
class TestPrazoLifecycle:
    """Valida as regras de transição de status e conformidade temporal."""

    @pytest.fixture
    def prazo_base(self) -> PrazoProcessual:
        return PrazoProcessual(
            processo_id=uuid.uuid4(),
            descricao="Contestação",
            dias_totais=15,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
            data_base=date(2024, 10, 2),
            data_publicacao=date(2024, 10, 3),
            data_inicio_contagem=date(2024, 10, 4),
            data_vencimento=date(2024, 10, 24),
        )

    def test_cumprimento_tempestivo(self, prazo_base: PrazoProcessual) -> None:
        """Cumprimento antes ou no próprio dia do vencimento é tempestivo."""
        prazo_base.cumprir(data_cumprimento=date(2024, 10, 24), observacao="Protocolo TJ-9988")

        assert prazo_base.status == StatusPrazo.CUMPRIDO_TEMPESTIVO
        assert prazo_base.data_cumprimento == date(2024, 10, 24)
        assert prazo_base.observacao_cumprimento == "Protocolo TJ-9988"

    def test_cumprimento_intempestivo(self, prazo_base: PrazoProcessual) -> None:
        """Cumprimento posterior ao termo fatal resulta em intempestividade."""
        prazo_base.cumprir(data_cumprimento=date(2024, 10, 25), observacao="Protocolado com atraso")

        assert prazo_base.status == StatusPrazo.CUMPRIDO_INTEMPESTIVO
        assert prazo_base.data_cumprimento == date(2024, 10, 25)

    def test_cancelamento_de_prazo_pendente(self, prazo_base: PrazoProcessual) -> None:
        """Prazo pendente pode ser cancelado."""
        prazo_base.cancelar(motivo="Homologação de acordo prévio")

        assert prazo_base.status == StatusPrazo.CANCELADO
        assert prazo_base.observacao_cumprimento == "Homologação de acordo prévio"

    def test_rejeitar_cancelamento_de_prazo_cumprido(self, prazo_base: PrazoProcessual) -> None:
        """Não é permitido cancelar um prazo já cumprido."""
        prazo_base.cumprir(data_cumprimento=date(2024, 10, 20))

        with pytest.raises(InvalidDeadlineStateTransitionError):
            prazo_base.cancelar()

    def test_avaliar_expiracao_sem_cumprimento(self, prazo_base: PrazoProcessual) -> None:
        """Transita para EXPIRADO quando a data de referência ultrapassa o vencimento."""
        prazo_base.avaliar_expiracao(data_referencia=date(2024, 10, 25))
        assert prazo_base.status == StatusPrazo.EXPIRADO

    def test_rejeitar_prazo_com_dias_invalidos(self) -> None:
        """Invariante: dias totais deve ser estritamente maior que zero."""
        with pytest.raises(InvalidDeadlineDaysError):
            PrazoProcessual(
                processo_id=uuid.uuid4(),
                descricao="Inválido",
                dias_totais=0,
                tipo_comunicacao=TipoComunicacao.DJE,
                tipo_contagem=TipoContagem.DIAS_UTEIS,
                data_base=date(2024, 10, 2),
                data_publicacao=date(2024, 10, 3),
                data_inicio_contagem=date(2024, 10, 4),
                data_vencimento=date(2024, 10, 24),
            )
