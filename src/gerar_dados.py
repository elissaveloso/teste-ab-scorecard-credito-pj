"""
Gera empresas (PJ) fictícias pedindo capital de giro.

Cada empresa recebe:
  * dados cadastrais e de bureau (os dois scorecards enxergam);
  * dados transacionais de recebimentos (só o scorecard v2 enxerga);
  * uma probabilidade "verdadeira" de virar mau pagador, que ninguém no
    mundo real conhece — aqui ela existe só para a simulação funcionar.

Nada aqui representa empresas reais. Os identificadores são do tipo
"EMP-0000001" justamente para não parecer CNPJ.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

PORTES = ["MEI", "ME", "EPP"]
PROB_PORTES = [0.40, 0.40, 0.20]
# faturamento mensal típico (mediana) por porte, em R$
FATURAMENTO_MEDIANO = {"MEI": 5_500, "ME": 38_000, "EPP": 240_000}
FATURAMENTO_TETO = {"MEI": 6_750, "ME": 400_000, "EPP": 4_000_000}

SETORES = ["Comercio", "Servicos", "Industria", "Construcao"]
PROB_SETORES = [0.40, 0.40, 0.12, 0.08]

REGIOES = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
PROB_REGIOES = [0.50, 0.18, 0.18, 0.09, 0.05]

# Peso de cada característica no risco verdadeiro (escala logit)
EFEITO_PORTE = {"MEI": 0.35, "ME": 0.0, "EPP": -0.25}
EFEITO_SETOR = {"Comercio": 0.0, "Servicos": -0.05, "Industria": -0.15, "Construcao": 0.35}


def _sigmoide(x):
    return 1.0 / (1.0 + np.exp(-x))


def _datas_aleatorias(rng, inicio: date, fim: date, n: int) -> pd.Series:
    """Sorteia n datas entre inicio e fim (inclusive)."""
    dias = (fim - inicio).days + 1
    offsets = rng.integers(0, dias, size=n)
    return pd.to_datetime([inicio + timedelta(days=int(d)) for d in offsets])


def gerar_empresas(rng: np.random.Generator, n: int, inicio: date, fim: date,
                   prefixo_id: str, id_inicial: int = 1) -> pd.DataFrame:
    """Cria n propostas de crédito de empresas diferentes entre inicio e fim."""
    df = pd.DataFrame({
        "id_empresa": [f"{prefixo_id}-{i:07d}" for i in range(id_inicial, id_inicial + n)],
        "data_proposta": _datas_aleatorias(rng, inicio, fim, n),
        "porte": rng.choice(PORTES, size=n, p=PROB_PORTES),
        "setor": rng.choice(SETORES, size=n, p=PROB_SETORES),
        "regiao": rng.choice(REGIOES, size=n, p=PROB_REGIOES),
    })

    # Idade da empresa: muitas novas, cauda longa de empresas antigas
    df["idade_empresa_meses"] = np.clip(
        np.round(rng.lognormal(mean=np.log(40), sigma=0.9, size=n)), 2, 360
    ).astype(int)

    # Faturamento mensal depende do porte
    mediana = df["porte"].map(FATURAMENTO_MEDIANO).to_numpy()
    teto = df["porte"].map(FATURAMENTO_TETO).to_numpy()
    fat = mediana * rng.lognormal(mean=0, sigma=0.55, size=n)
    df["faturamento_mensal"] = np.round(np.minimum(fat, teto), 2)

    # Restrições em bureau: a maioria tem zero
    tem_restricao = rng.random(n) < 0.22
    df["restricoes_bureau"] = np.where(tem_restricao, 1 + rng.poisson(0.9, size=n), 0)

    df["consultas_90d"] = rng.poisson(2.2, size=n)
    df["endividamento_pct"] = np.round(rng.beta(2.2, 5.0, size=n), 4)  # dívida / faturamento anual
    df["socio_com_restricao"] = (rng.random(n) < 0.10 + 0.10 * tem_restricao).astype(int)

    # Dados transacionais (Pix/cartão) — informação que o v1 não tem.
    # Empresas mais antigas tendem a receber com mais regularidade,
    # mas boa parte da variação é independente do bureau.
    base_reg = rng.beta(5, 3, size=n)
    ajuste_idade = 0.08 * np.tanh((df["idade_empresa_meses"].to_numpy() - 36) / 36)
    df["regularidade_recebimentos"] = np.round(np.clip(base_reg + ajuste_idade, 0, 1), 4)
    df["tendencia_faturamento_6m"] = np.round(rng.normal(0.0, 0.15, size=n), 4)

    # Valor pedido e prazo
    df["valor_solicitado"] = np.round(
        df["faturamento_mensal"] * rng.uniform(0.6, 2.0, size=n), -2
    ).clip(lower=1_000)
    df["prazo_meses"] = rng.choice([12, 18, 24], size=n, p=[0.45, 0.35, 0.20])

    df["pd_verdadeira"] = probabilidade_verdadeira(df, rng)
    return df.sort_values("data_proposta").reset_index(drop=True)


def probabilidade_verdadeira(df: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    """Probabilidade real de Ever 90 em 6 meses (desconhecida no mundo real)."""
    mediana = df["porte"].map(FATURAMENTO_MEDIANO).to_numpy()
    logit = (
        -3.05
        + 0.75 * np.minimum(df["restricoes_bureau"].to_numpy(), 4)
        + 0.10 * df["consultas_90d"].to_numpy()
        + 2.20 * (df["endividamento_pct"].to_numpy() - 0.30)
        - 0.45 * np.log(df["idade_empresa_meses"].to_numpy() / 36)
        - 0.20 * np.log(df["faturamento_mensal"].to_numpy() / mediana)
        + df["porte"].map(EFEITO_PORTE).to_numpy()
        + df["setor"].map(EFEITO_SETOR).to_numpy()
        + 0.55 * df["socio_com_restricao"].to_numpy()
        # o que só o dado transacional revela:
        - 3.20 * (df["regularidade_recebimentos"].to_numpy() - 0.62)
        - 2.00 * df["tendencia_faturamento_6m"].to_numpy()
        # risco que nenhum modelo enxerga
        + rng.normal(0, 0.45, size=len(df))
    )
    return np.round(_sigmoide(logit), 6)


def sortear_resultado(rng: np.random.Generator, pd_verdadeira: np.ndarray) -> np.ndarray:
    """1 = mau (Ever 90 MOB 6), 0 = bom."""
    return (rng.random(len(pd_verdadeira)) < pd_verdadeira).astype(int)


def adicionar_recorrentes(rng: np.random.Generator, df: pd.DataFrame, pct: float,
                          fim: date) -> pd.DataFrame:
    """
    Algumas empresas reprovadas pedem crédito de novo meses depois.
    Elas mantêm o mesmo id_empresa — é por isso que a randomização é feita
    pelo id da empresa, e não pela proposta: a mesma empresa precisa cair
    sempre no mesmo braço do teste.
    """
    n = int(len(df) * pct)
    limite = pd.Timestamp(fim) - pd.Timedelta(days=60)
    candidatas = df[df["data_proposta"] <= limite]
    origem = candidatas.sample(n=n, random_state=int(rng.integers(1e9))).copy()

    atraso = rng.integers(45, 180, size=n)
    origem["data_proposta"] = (origem["data_proposta"] + pd.to_timedelta(atraso, unit="D")).clip(
        upper=pd.Timestamp(fim)
    )
    # alguns números mudam um pouco entre um pedido e outro
    origem["consultas_90d"] = origem["consultas_90d"] + rng.integers(0, 3, size=n)
    origem["valor_solicitado"] = (origem["valor_solicitado"] * rng.uniform(0.7, 1.0, size=n)).round(-2)
    return (
        pd.concat([df, origem], ignore_index=True)
        .sort_values("data_proposta")
        .reset_index(drop=True)
    )
