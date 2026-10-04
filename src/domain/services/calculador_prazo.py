"""Motor determinístico de cálculo de prazos processuais (CPC/2015)."""

from datetime import date, timedelta

from src.domain.exceptions import InvalidDeadlineDaysError
from src.domain.models.prazo import (
    DiaMemorial,
    ResultadoContagemPrazo,
    TipoComunicacao,
    TipoContagem,
)
from src.domain.services.calendario_forense import CalendarioForense


class CalculadorPrazo:
    """Computa prazos processuais em conformidade com os Arts. 216, 219, 220 e 224 do CPC/2015."""

    @classmethod
    def calcular(
        cls,
        data_base: date,
        dias: int,
        tipo_comunicacao: TipoComunicacao = TipoComunicacao.DJE,
        tipo_contagem: TipoContagem = TipoContagem.DIAS_UTEIS,
        suspensoes_especificas: dict[date, str] | None = None,
    ) -> ResultadoContagemPrazo:
        """Executa a contagem formal de prazo processual com memorial dia a dia.

        Regras aplicadas:
        - DJE (Art. 224, §§ 2º e 3º): Se disponibilizado em dia útil, considera-se publicado
          no 1º dia útil seguinte. A contagem inicia no 1º dia útil seguinte à publicação.
        - Não-DJE: A data de intimação é a publicação. Se recair em dia inútil, prorroga-se (Art. 224, § 1º).
        - Art. 224, caput: Exclui o dia do começo (dies a quo) e inclui o do vencimento (dies ad quem).
        - Art. 219: Cômputo estrito de dias úteis (quando TipoContagem.DIAS_UTEIS).
        - Art. 224, § 1º: Vencimento protraído para o primeiro dia útil seguinte se recair em dia inútil.
        """
        if dias <= 0:
            raise InvalidDeadlineDaysError(dias)

        susp = suspensoes_especificas or {}

        # 1. Determinação da Data de Publicação
        if tipo_comunicacao == TipoComunicacao.DJE:
            data_disponibilizacao: date | None = data_base
            # Caso a disponibilização ocorra em dia não útil, protrai-se para o primeiro útil
            disponibilizacao_efetiva = (
                data_base
                if CalendarioForense.eh_dia_util(data_base, susp)
                else CalendarioForense.proximo_dia_util(data_base, susp)
            )
            # Publicação é o primeiro dia útil seguinte à disponibilização (Art. 224, § 2º)
            data_publicacao = CalendarioForense.proximo_dia_util(disponibilizacao_efetiva, susp)
        else:
            data_disponibilizacao = None
            # Intimação pessoal/eletrônica direta
            if CalendarioForense.eh_dia_util(data_base, susp):
                data_publicacao = data_base
            else:
                data_publicacao = CalendarioForense.proximo_dia_util(data_base, susp)

        # 2. Determinação do Dies a Quo (Art. 224, § 3º e caput)
        # O dia do começo formal é o primeiro dia útil seguinte à publicação (excluído do cômputo)
        data_inicio_contagem = CalendarioForense.proximo_dia_util(data_publicacao, susp)

        # 3. Execução da Contagem e Montagem do Memorial Analítico
        memorial: list[DiaMemorial] = []
        dias_contados = 0
        cursor = data_inicio_contagem
        primeiro_dia_util_contado: date | None = None

        if tipo_contagem == TipoContagem.DIAS_UTEIS:
            while dias_contados < dias:
                util, motivo = CalendarioForense.obter_motivo_inutilidade(cursor, susp)
                if util:
                    dias_contados += 1
                    if primeiro_dia_util_contado is None:
                        primeiro_dia_util_contado = cursor
                    memorial.append(
                        DiaMemorial(
                            data=cursor,
                            numero_dia_util=dias_contados,
                            util=True,
                            motivo_inutilidade=None,
                        )
                    )
                else:
                    memorial.append(
                        DiaMemorial(
                            data=cursor,
                            numero_dia_util=None,
                            util=False,
                            motivo_inutilidade=motivo,
                        )
                    )

                if dias_contados == dias:
                    data_vencimento = cursor
                    break

                cursor += timedelta(days=1)

        else:
            # DIAS_CORRIDOS: conta todos os dias cronológicos
            primeiro_dia_util_contado = cursor
            while dias_contados < dias:
                dias_contados += 1
                util, motivo = CalendarioForense.obter_motivo_inutilidade(cursor, susp)
                memorial.append(
                    DiaMemorial(
                        data=cursor,
                        numero_dia_util=dias_contados,
                        util=util,
                        motivo_inutilidade=motivo if not util else None,
                    )
                )

                if dias_contados == dias:
                    data_vencimento = cursor
                    break

                cursor += timedelta(days=1)

            # Prorrogação do termo final se cair em dia não útil (Art. 224, § 1º)
            if not CalendarioForense.eh_dia_util(data_vencimento, susp):
                cursor = data_vencimento + timedelta(days=1)
                while not CalendarioForense.eh_dia_util(cursor, susp):
                    util, motivo = CalendarioForense.obter_motivo_inutilidade(cursor, susp)
                    memorial.append(
                        DiaMemorial(
                            data=cursor,
                            numero_dia_util=None,
                            util=False,
                            motivo_inutilidade=f"Prorrogação de vencimento: {motivo}",
                        )
                    )
                    cursor += timedelta(days=1)

                data_vencimento = cursor
                memorial.append(
                    DiaMemorial(
                        data=data_vencimento,
                        numero_dia_util=dias,
                        util=True,
                        motivo_inutilidade="Termo final prorrogado para primeiro dia útil",
                    )
                )

        assert primeiro_dia_util_contado is not None

        return ResultadoContagemPrazo(
            dias_totais=dias,
            tipo_contagem=tipo_contagem,
            tipo_comunicacao=tipo_comunicacao,
            data_disponibilizacao=data_disponibilizacao,
            data_publicacao=data_publicacao,
            data_inicio_contagem=data_inicio_contagem,
            data_primeiro_dia_util=primeiro_dia_util_contado,
            data_vencimento=data_vencimento,
            memorial=tuple(memorial),
        )
