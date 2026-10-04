"""Testes unitários exaustivos para o motor de prazos processuais (CPC/2015)."""

from datetime import date

import pytest

from src.domain.exceptions import InvalidDeadlineDaysError
from src.domain.models.prazo import TipoComunicacao, TipoContagem
from src.domain.services.calculador_prazo import CalculadorPrazo
from src.domain.services.calendario_forense import CalendarioForense


@pytest.mark.unit
class TestCalculadorPrazoCPC:
    """Valida as regras dos Arts. 216, 219, 220 e 224 do CPC/2015."""

    def test_computus_pascoa_deterministico(self) -> None:
        """Valida o cálculo do Domingo de Páscoa e feriados móveis derivados."""
        # Ano de 2024: Páscoa em 31/03/2024
        assert CalendarioForense.calcular_pascoa(2024) == date(2024, 3, 31)

        # Ano de 2025: Páscoa em 20/04/2025
        assert CalendarioForense.calcular_pascoa(2025) == date(2025, 4, 20)

        # Ano de 2026: Páscoa em 05/04/2026
        assert CalendarioForense.calcular_pascoa(2026) == date(2026, 4, 5)

    def test_prazo_quinze_dias_dje_quarta_feira(self) -> None:
        """Contagem padrão de 15 dias úteis com disponibilização em dia útil normal.

        Quarta-feira (02/10/2024): Disponibilização no DJe.
        Quinta-feira (03/10/2024): Publicação formal (Art. 224, § 2º).
        Sexta-feira (04/10/2024): Início do cômputo (dia 1).
        Feriado de 12/10/2024 recai em sábado (sem impacto nos dias úteis semanais).
        Vencimento (dia 15 útil): 24/10/2024 (quinta-feira).
        """
        resultado = CalculadorPrazo.calcular(
            data_base=date(2024, 10, 2),
            dias=15,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
        )

        assert resultado.data_disponibilizacao == date(2024, 10, 2)
        assert resultado.data_publicacao == date(2024, 10, 3)
        assert resultado.data_inicio_contagem == date(2024, 10, 4)
        assert resultado.data_primeiro_dia_util == date(2024, 10, 4)
        assert resultado.data_vencimento == date(2024, 10, 24)
        assert len([d for d in resultado.memorial if d.util]) == 15

    def test_prazo_dje_disponibilizado_na_sexta_feira(self) -> None:
        """Disponibilização na sexta-feira com transição por fim de semana.

        Sexta-feira (04/10/2024): Disponibilização no DJe.
        Segunda-feira (07/10/2024): Publicação formal.
        Terça-feira (08/10/2024): Início da contagem (dia 1).
        Prazo de 5 dias úteis (ex: Embargos de Declaração).
        Termo final: Segunda-feira (14/10/2024).
        """
        resultado = CalculadorPrazo.calcular(
            data_base=date(2024, 10, 4),
            dias=5,
            tipo_comunicacao=TipoComunicacao.DJE,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
        )

        assert resultado.data_publicacao == date(2024, 10, 7)
        assert resultado.data_inicio_contagem == date(2024, 10, 8)
        assert resultado.data_primeiro_dia_util == date(2024, 10, 8)
        assert resultado.data_vencimento == date(2024, 10, 14)

    def test_suspensao_recesso_forense_art_220(self) -> None:
        """Suspensão contínua de prazos entre 20 de dezembro e 20 de janeiro.

        Prazo de 5 dias úteis com início em 17/12/2024 (terça-feira).
        Dias contados em 2024:
          - Dia 1: 17/12/2024 (terça)
          - Dia 2: 18/12/2024 (quarta)
          - Dia 3: 19/12/2024 (quinta)
        20/12/2024 a 20/01/2025: Suspenso pelo Art. 220 do CPC.
        Retomada:
          - 21/01/2025 (terça): Dia 4
          - 22/01/2025 (quarta): Dia 5 (Vencimento)
        """
        resultado = CalculadorPrazo.calcular(
            data_base=date(2024, 12, 16),
            dias=5,
            tipo_comunicacao=TipoComunicacao.INTIMACAO_ELETRONICA,
            tipo_contagem=TipoContagem.DIAS_UTEIS,
        )

        assert resultado.data_publicacao == date(2024, 12, 16)
        assert resultado.data_inicio_contagem == date(2024, 12, 17)
        assert resultado.data_vencimento == date(2025, 1, 22)

        # Checa presença de registro do recesso no memorial
        dias_recesso = [
            m
            for m in resultado.memorial
            if m.motivo_inutilidade == "Recesso Forense (Art. 220 do CPC)"
        ]
        assert len(dias_recesso) >= 30

    def test_dias_corridos_com_prorrogacao_termo_final(self) -> None:
        """Prazos em dias corridos com vencimento em sábado prorrogado para segunda-feira."""
        # Intimação na quinta-feira (03/10/2024), prazo de 2 dias corridos:
        # Exclui o dia do começo: 03/10/2024
        # Dia 1: 04/10/2024 (sexta-feira)
        # Dia 2: 05/10/2024 (sábado - vencimento protraído para segunda-feira 07/10/2024)
        resultado = CalculadorPrazo.calcular(
            data_base=date(2024, 10, 3),
            dias=2,
            tipo_comunicacao=TipoComunicacao.INTIMACAO_ELETRONICA,
            tipo_contagem=TipoContagem.DIAS_CORRIDOS,
        )

        assert resultado.data_vencimento == date(2024, 10, 7)

    def test_rejeitar_dias_menor_ou_igual_a_zero(self) -> None:
        """Prazos com 0 ou dias negativos violam invariante de domínio."""
        with pytest.raises(InvalidDeadlineDaysError):
            CalculadorPrazo.calcular(
                data_base=date(2024, 10, 1),
                dias=0,
            )
