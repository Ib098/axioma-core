"""Motor de validação e decomposição da numeração única de processos judiciais (CNJ).

Implementa o algoritmo determinístico oficial Módulo 97 Base 10 estabelecido
pela Resolução CNJ nº 65/2008.
"""

import re
from dataclasses import dataclass

from src.domain.exceptions import CNJCheckDigitError, CNJFormatError


@dataclass(frozen=True)
class DadosCNJ:
    """Representação imutável dos blocos decompostos de um número processual CNJ."""

    numero_sequencial: str
    digito_verificador: str
    ano: int
    segmento_justica: int
    tribunal: int
    origem: int

    @property
    def formatado(self) -> str:
        """Retorna o número no padrão canônico mascarado: NNNNNNN-DD.AAAA.J.TR.OOOO."""
        return (
            f"{self.numero_sequencial}-{self.digito_verificador}."
            f"{self.ano:04d}.{self.segmento_justica}."
            f"{self.tribunal:02d}.{self.origem:04d}"
        )

    @property
    def apenas_digitos(self) -> str:
        """Retorna os 20 dígitos numéricos contínuos sem formatação."""
        return (
            f"{self.numero_sequencial}{self.digito_verificador}"
            f"{self.ano:04d}{self.segmento_justica}"
            f"{self.tribunal:02d}{self.origem:04d}"
        )


class ValidadorCNJ:
    """Serviço de domínio responsável por validar, calcular dígitos e decompor números CNJ."""

    _PADRAO_MASCARADO: re.Pattern[str] = re.compile(
        r"^(\d{7})-(\d{2})\.(\d{4})\.(\d{1})\.(\d{2})\.(\d{4})$"
    )
    _PADRAO_APENAS_DIGITOS: re.Pattern[str] = re.compile(
        r"^(\d{7})(\d{2})(\d{4})(\d{1})(\d{2})(\d{4})$"
    )

    @classmethod
    def calcular_digito_verificador(
        cls,
        sequencial: str,
        ano: int,
        segmento_justica: int,
        tribunal: int,
        origem: int,
    ) -> str:
        """Calcula o dígito verificador DD (dois dígitos) via Módulo 97 Base 10.

        Fórmula: DD = 98 - ((sequencial * 10^13 + ano * 10^9 + segmento * 10^8 +
                            tribunal * 10^6 + origem * 10^2) % 97)
        """
        # Concatenação posicional com dois zeros ao final (equivalente a * 10^2)
        bloco_numerico = (
            f"{sequencial.zfill(7)}{ano:04d}{segmento_justica}{tribunal:02d}{origem:04d}00"
        )
        resto = int(bloco_numerico) % 97
        digito = 98 - resto
        return f"{digito:02d}"

    @classmethod
    def validar(cls, cnj_raw: str) -> DadosCNJ:
        """Valida a máscara e a consistência matemática do dígito verificador.

        Raises:
            CNJFormatError: Se a string não obedecer aos padrões formal ou desformatado.
            CNJCheckDigitError: Se o dígito verificador divergir do valor calculado.
        """
        texto_limpo = cnj_raw.strip()

        match = cls._PADRAO_MASCARADO.match(texto_limpo)
        if not match:
            match = cls._PADRAO_APENAS_DIGITOS.match(texto_limpo)

        if not match:
            raise CNJFormatError(
                cnj_raw=cnj_raw,
                reason="O número deve conter 20 dígitos no formato NNNNNNN-DD.AAAA.J.TR.OOOO ou somente dígitos numéricos.",
            )

        sequencial, digito_informado, ano_str, seg_str, trib_str, orig_str = match.groups()

        ano = int(ano_str)
        segmento = int(seg_str)
        tribunal = int(trib_str)
        origem = int(orig_str)

        digito_calculado = cls.calcular_digito_verificador(
            sequencial=sequencial,
            ano=ano,
            segmento_justica=segmento,
            tribunal=tribunal,
            origem=origem,
        )

        if digito_informado != digito_calculado:
            raise CNJCheckDigitError(
                cnj=texto_limpo,
                expected_digit=digito_calculado,
                actual_digit=digito_informado,
            )

        return DadosCNJ(
            numero_sequencial=sequencial,
            digito_verificador=digito_informado,
            ano=ano,
            segmento_justica=segmento,
            tribunal=tribunal,
            origem=origem,
        )
