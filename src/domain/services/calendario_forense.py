"""Serviço determinístico de calendário forense e feriados nacionais."""

from datetime import date, timedelta

from src.domain.models.prazo import Feriado, MotivoDiaNaoUtil


class CalendarioForense:
    """Fornece a determinação exata de dias úteis e causas de suspensão no âmbito processual."""

    @staticmethod
    def calcular_pascoa(ano: int) -> date:
        """Calcula o Domingo de Páscoa usando o algoritmo aritmético do Computus (Meeus/Jones)."""
        a = ano % 19
        b = ano // 100
        c = ano % 100
        d = b // 4
        e = b % 4
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i = c // 4
        k = c % 4
        l_val = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * l_val) // 451
        mes = (h + l_val - 7 * m + 114) // 31
        dia = ((h + l_val - 7 * m + 114) % 31) + 1
        return date(ano, mes, dia)

    @classmethod
    def obter_feriados_ano(cls, ano: int) -> dict[date, Feriado]:
        """Gera o catálogo de feriados federais e regimentais da Justiça para o ano civil."""
        feriados: dict[date, Feriado] = {}

        def _adicionar(dt: date, desc: str, motivo: MotivoDiaNaoUtil) -> None:
            feriados[dt] = Feriado(data=dt, descricao=desc, motivo=motivo)

        # Feriados Federais Fixos (Lei 662/1949, Lei 10.607/2002 e Lei 14.759/2023)
        _adicionar(date(ano, 1, 1), "Confraternização Universal", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 4, 21), "Tiradentes", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 5, 1), "Dia do Trabalho", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 9, 7), "Independência do Brasil", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 10, 12), "Nossa Senhora Aparecida", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 11, 2), "Finados", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 11, 15), "Proclamação da República", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 11, 20), "Dia da Consciência Negra", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(date(ano, 12, 25), "Natal", MotivoDiaNaoUtil.FERIADO_NACIONAL)

        # Feriados Móveis Forenses (Derivados da Páscoa e Art. 62 da Lei 5.010/1966)
        domingo_pascoa = cls.calcular_pascoa(ano)
        segunda_carnaval = domingo_pascoa - timedelta(days=48)
        terca_carnaval = domingo_pascoa - timedelta(days=47)
        quarta_cinzas = domingo_pascoa - timedelta(days=46)
        quinta_santa = domingo_pascoa - timedelta(days=3)
        sexta_santa = domingo_pascoa - timedelta(days=2)
        corpus_christi = domingo_pascoa + timedelta(days=60)

        _adicionar(
            segunda_carnaval, "Segunda-feira de Carnaval", MotivoDiaNaoUtil.FERIADO_REGIMENTAL
        )
        _adicionar(terca_carnaval, "Terça-feira de Carnaval", MotivoDiaNaoUtil.FERIADO_REGIMENTAL)
        _adicionar(quarta_cinzas, "Quarta-feira de Cinzas", MotivoDiaNaoUtil.FERIADO_REGIMENTAL)
        _adicionar(quinta_santa, "Quinta-feira Santa", MotivoDiaNaoUtil.FERIADO_REGIMENTAL)
        _adicionar(sexta_santa, "Sexta-feira da Paixão", MotivoDiaNaoUtil.FERIADO_NACIONAL)
        _adicionar(corpus_christi, "Corpus Christi", MotivoDiaNaoUtil.FERIADO_REGIMENTAL)

        return feriados

    @classmethod
    def eh_recesso_forense_art_220(cls, data_alvo: date) -> bool:
        """Verifica se a data recai no período de recesso do Art. 220 do CPC (20/dez a 20/jan)."""
        mes, dia = data_alvo.month, data_alvo.day
        if mes == 12 and dia >= 20:
            return True
        if mes == 1 and dia <= 20:
            return True
        return False

    @classmethod
    def obter_motivo_inutilidade(
        cls,
        data_alvo: date,
        suspensoes_especificas: dict[date, str] | None = None,
    ) -> tuple[bool, str | None]:
        """Avalia se um dia é útil e retorna a justificativa legal se for inútil.

        Retorna:
            (eh_util: bool, motivo_descricao: str | None)
        """
        # 1. Recesso Forense (Art. 220 do CPC - Suspensão legal estrita contínua de 20/dez a 20/jan)
        if cls.eh_recesso_forense_art_220(data_alvo):
            return False, "Recesso Forense (Art. 220 do CPC)"

        # 2. Fins de semana (Art. 216 do CPC)
        if data_alvo.weekday() == 5:
            return False, "Sábado (Art. 216 do CPC)"
        if data_alvo.weekday() == 6:
            return False, "Domingo (Art. 216 do CPC)"

        # 3. Feriados Nacionais e Regimentais
        feriados_ano = cls.obter_feriados_ano(data_alvo.year)
        if data_alvo in feriados_ano:
            return False, f"Feriado: {feriados_ano[data_alvo].descricao}"

        # 4. Suspensões locais/específicas parametrizadas
        if suspensoes_especificas and data_alvo in suspensoes_especificas:
            return False, f"Suspensão Local: {suspensoes_especificas[data_alvo]}"

        return True, None

    @classmethod
    def eh_dia_util(
        cls,
        data_alvo: date,
        suspensoes_especificas: dict[date, str] | None = None,
    ) -> bool:
        """Verifica de forma estrita a utilidade forense do dia."""
        util, _ = cls.obter_motivo_inutilidade(data_alvo, suspensoes_especificas)
        return util

    @classmethod
    def proximo_dia_util(
        cls,
        data_referencia: date,
        suspensoes_especificas: dict[date, str] | None = None,
    ) -> date:
        """Calcula o primeiro dia útil subsequente à data informada."""
        cursor = data_referencia + timedelta(days=1)
        while not cls.eh_dia_util(cursor, suspensoes_especificas):
            cursor += timedelta(days=1)
        return cursor
