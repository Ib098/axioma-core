"""Testes unitários determinísticos para a validação de numeração processual CNJ."""

import pytest

from src.domain.exceptions import CNJCheckDigitError, CNJFormatError
from src.domain.services.validador_cnj import ValidadorCNJ


@pytest.mark.unit
class TestValidadorCNJ:
    """Valida a implementação da Resolução CNJ nº 65/2008 (Módulo 97 Base 10)."""

    def test_calcular_digito_verificador_deterministico(self) -> None:
        """Assegura a exatidão aritmética do cálculo de dígito duplo."""
        digito = ValidadorCNJ.calcular_digito_verificador(
            sequencial="0000000",
            ano=2024,
            segmento_justica=8,
            tribunal=10,
            origem=1,
        )
        assert digito == "07"

    def test_validar_cnj_formatado_com_sucesso(self, cnj_valido_padrao: str) -> None:
        """Verifica a decomposição correta dos blocos a partir da máscara canônica."""
        dados = ValidadorCNJ.validar(cnj_valido_padrao)

        assert dados.numero_sequencial == "0000000"
        assert dados.digito_verificador == "07"
        assert dados.ano == 2024
        assert dados.segmento_justica == 8
        assert dados.tribunal == 10
        assert dados.origem == 1
        assert dados.formatado == cnj_valido_padrao
        assert dados.apenas_digitos == "00000000720248100001"

    def test_validar_cnj_apenas_digitos_com_sucesso(self) -> None:
        """Verifica a validação de string contínua sem pontuação."""
        cnj_puro = "00000000720248100001"
        dados = ValidadorCNJ.validar(cnj_puro)

        assert dados.digito_verificador == "07"
        assert dados.formatado == "0000000-07.2024.8.10.0001"

    def test_validar_cnj_com_espacos_em_branco(self, cnj_valido_padrao: str) -> None:
        """Garante a sanitização contra espaços periféricos."""
        entrada = f"  {cnj_valido_padrao}  "
        dados = ValidadorCNJ.validar(entrada)
        assert dados.formatado == cnj_valido_padrao

    def test_rejeitar_cnj_com_digito_verificador_invalido(self) -> None:
        """Garante a recusa determinística quando o dígito informado diverge do calculado."""
        cnj_adulterado = "0000000-99.2024.8.10.0001"

        with pytest.raises(CNJCheckDigitError) as exc_info:
            ValidadorCNJ.validar(cnj_adulterado)

        assert exc_info.value.details["expected_digit"] == "07"
        assert exc_info.value.details["actual_digit"] == "99"

    @pytest.mark.parametrize(
        "cnj_invalido",
        [
            "",
            "12345",
            "0000000-07.2024.8.10",
            "0000000-07.2024.8.10.00011",
            "ABC0000-07.2024.8.10.0001",
            "0000000-07-2024-8-10-0001",
        ],
    )
    def test_rejeitar_formatos_invalidos(self, cnj_invalido: str) -> None:
        """Rejeita strings fora das especificações de tamanho ou máscara."""
        with pytest.raises(CNJFormatError):
            ValidadorCNJ.validar(cnj_invalido)
