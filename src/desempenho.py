"""
Simula a vida de cada contrato mês a mês (o "fechamento" de carteira).

Para cada contrato liberado:
  * sorteia se ele vira mau usando a probabilidade verdadeira da empresa;
  * se vira mau, escolhe em que parcela ele para de pagar (m0) e o atraso
    cresce 30 dias por mês a partir dali (sem cura);
  * entre os bons, uma parte atrasa uma parcela e regulariza (atraso leve) e
    uma parte pequena só entra em default depois do 6º mês (default tardio).

MOB (month on book) 1 = primeiro mês depois da liberação.
Só gera linhas até a data-base: safras recentes ficam "imaturas".
"""
import numpy as np
import pandas as pd

PROB_M0_MAU = {1: 0.40, 2: 0.25, 3: 0.20, 4: 0.15}  # m0 <= 4 -> 90 dias até o MOB 6
PCT_ATRASO_LEVE = 0.08
PCT_DEFAULT_TARDIO = 0.03


def parcela_price(valor: float, taxa: float, prazo: int) -> float:
    return valor * taxa / (1 - (1 + taxa) ** -prazo)


def saldo_price(valor: float, taxa: float, prazo: int, pagas: int) -> float:
    """Saldo devedor depois de 'pagas' parcelas na tabela Price."""
    if pagas >= prazo:
        return 0.0
    pmt = parcela_price(valor, taxa, prazo)
    fator = (1 + taxa) ** pagas
    return max(valor * fator - pmt * (fator - 1) / taxa, 0.0)


def simular_contratos(contratos: pd.DataFrame, data_base: pd.Timestamp,
                      rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Recebe os contratos (com pd_verdadeira) e devolve:
      - contratos com a coluna m0_default (mês em que parou de pagar, ou 0)
      - tabela desempenho_mensal (uma linha por contrato por MOB)
    """
    n = len(contratos)
    mau6 = rng.random(n) < contratos["pd_verdadeira"].to_numpy()

    m0 = np.zeros(n, dtype=int)
    m0[mau6] = rng.choice(list(PROB_M0_MAU), size=mau6.sum(), p=list(PROB_M0_MAU.values()))
    tardio = (~mau6) & (rng.random(n) < PCT_DEFAULT_TARDIO)
    m0[tardio] = rng.integers(5, 13, size=tardio.sum())
    prazo = contratos["prazo_meses"].to_numpy()
    m0[m0 > prazo] = 0  # default depois do fim do contrato não existe

    leve = (m0 == 0) & (rng.random(n) < PCT_ATRASO_LEVE)
    mes_leve = np.where(leve, rng.integers(1, 7, size=n), 0)

    liberacao = pd.to_datetime(contratos["data_liberacao"])
    # quantos meses fechados existem entre a liberação e a data-base
    mob_max = ((data_base.year * 12 + data_base.month) - (liberacao.dt.year * 12 + liberacao.dt.month)).to_numpy()

    linhas = []
    valores = contratos["valor_liberado"].to_numpy()
    taxas = contratos["taxa_am"].to_numpy()
    ids = contratos["id_contrato"].to_numpy()
    for i in range(n):
        ultimo_mob = min(int(mob_max[i]), int(prazo[i]))
        for mob in range(1, ultimo_mob + 1):
            if m0[i] and mob >= m0[i]:
                atraso = min(30 * (mob - m0[i] + 1), 360)
                pagas = m0[i] - 1  # saldo congela na última parcela paga
            else:
                atraso = 30 if (leve[i] and mob == mes_leve[i]) else 0
                pagas = mob
            linhas.append((ids[i], mob, atraso, round(saldo_price(valores[i], taxas[i], prazo[i], pagas), 2)))

    desempenho = pd.DataFrame(linhas, columns=["id_contrato", "mob", "dias_atraso", "saldo_devedor"])
    # data_ref = último dia do mês (mês da liberação + MOB)
    mes_num = dict(zip(ids, liberacao.dt.year * 12 + liberacao.dt.month - 1))
    alvo = desempenho["id_contrato"].map(mes_num) + desempenho["mob"]
    primeiro_dia = pd.to_datetime({"year": alvo // 12, "month": alvo % 12 + 1, "day": 1})
    desempenho["data_ref"] = primeiro_dia + pd.offsets.MonthEnd(0)
    contratos = contratos.assign(m0_default=m0)
    return contratos, desempenho
