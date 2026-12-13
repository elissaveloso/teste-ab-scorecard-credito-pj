"""
Mecânica do teste A/B: sorteio do braço, calibração do corte e decisão.

Três princípios que o código garante:
  1. O sorteio é feito pelo id da EMPRESA (hash), não pela proposta.
     A mesma empresa cai sempre no mesmo braço, mesmo se pedir crédito de novo.
  2. Os dois scores são calculados para TODO mundo ("modo sombra").
     Só o score do braço decide, mas o outro fica guardado para a análise de
     swap-set (quem um aprovaria e o outro não).
  3. As regras de política (idade mínima, restrições) são IGUAIS nos dois
     braços. A única coisa que muda entre eles é o scorecard — assim, qualquer
     diferença de resultado pode ser atribuída ao score.
"""
import hashlib

import numpy as np
import pandas as pd


def sortear_braco(id_empresa: str, sal: str, pct_desafiante: int,
                  campeao: str = "CAMPEAO", desafiante: str = "DESAFIANTE") -> str:
    """
    Sorteio determinístico: transforma "sal + id" num número de 0 a 99.
    Números abaixo de pct_desafiante vão para o desafiante.
    Mudar o "sal" gera um sorteio novo e independente para o próximo teste.
    """
    h = hashlib.sha256(f"{sal}|{id_empresa}".encode()).hexdigest()
    balde = int(h[:8], 16) % 100
    return desafiante if balde < pct_desafiante else campeao


def passa_regras_politica(df: pd.DataFrame, idade_minima: int, max_restricoes: int) -> pd.Series:
    """Motivo de reprovação pelas regras eliminatórias (vazio = passou)."""
    motivo = pd.Series("", index=df.index)
    motivo[df["restricoes_bureau"] > max_restricoes] = "RESTRICOES_BUREAU"
    motivo[df["idade_empresa_meses"] < idade_minima] = "IDADE_MINIMA"  # prevalece
    return motivo


def calibrar_corte_v2(df_calibracao: pd.DataFrame, corte_v1: int,
                      idade_minima: int, max_restricoes: int) -> tuple[int, float, float]:
    """
    Acha o menor corte do v2 que aprova, no máximo, a mesma proporção que o v1
    aprova hoje. Comparar os dois com a MESMA taxa de aprovação deixa a pergunta
    do teste limpa: "com o mesmo volume, o v2 escolhe clientes melhores?"
    """
    elegivel = passa_regras_politica(df_calibracao, idade_minima, max_restricoes) == ""
    taxa_v1 = (elegivel & (df_calibracao["score_v1"] >= corte_v1)).mean()

    melhor = None
    for corte in range(int(df_calibracao["score_v2"].min()), int(df_calibracao["score_v2"].max()) + 1):
        taxa_v2 = (elegivel & (df_calibracao["score_v2"] >= corte)).mean()
        if taxa_v2 <= taxa_v1:
            melhor = (corte, taxa_v2)
            break
    corte_v2, taxa_v2 = melhor
    return corte_v2, float(taxa_v1), float(taxa_v2)


def calibrar_faixas_v2(df_calibracao: pd.DataFrame, faixas_v1: list, corte_v1: int, corte_v2: int,
                       idade_minima: int, max_restricoes: int) -> list:
    """
    As faixas de risco definem limite e taxa de juros. Se o v2 usasse os mesmos
    pontos de corte do v1, ele jogaria mais gente na faixa A (o v2 espalha mais
    os scores) e daria desconto de juros sem querer — o teste passaria a medir
    "score + preço" ao mesmo tempo.
    Para isolar o score, as faixas do v2 são calibradas para ter a MESMA
    distribuição de aprovados por faixa que o v1 tem hoje.
    """
    elegivel = passa_regras_politica(df_calibracao, idade_minima, max_restricoes) == ""
    aprov_v1 = df_calibracao.loc[elegivel & (df_calibracao["score_v1"] >= corte_v1), "score_v1"].to_numpy()
    aprov_v2 = df_calibracao.loc[elegivel & (df_calibracao["score_v2"] >= corte_v2), "score_v2"].to_numpy()

    faixas_v2, acumulado = [], 0.0
    for nome, minimo, *resto in faixas_v1[:-1]:      # A, B, C (a última vai até o corte)
        acumulado += np.mean(faixa_de_risco(aprov_v1, faixas_v1) == nome)
        minimo_v2 = int(np.ceil(np.quantile(aprov_v2, 1 - acumulado)))
        faixas_v2.append((nome, minimo_v2, *resto))
    nome, _, *resto = faixas_v1[-1]
    faixas_v2.append((nome, 0, *resto))
    return faixas_v2


def faixa_de_risco(score: np.ndarray, faixas: list) -> np.ndarray:
    """Primeira faixa cujo score mínimo é atingido (faixas em ordem decrescente)."""
    resultado = np.full(len(score), faixas[-1][0], dtype=object)
    for nome, minimo, *_ in reversed(faixas):
        resultado[score >= minimo] = nome
    return resultado


def decidir(df: pd.DataFrame, cortes: dict, faixas: dict, idade_minima: int,
            max_restricoes: int, rng: np.random.Generator) -> pd.DataFrame:
    """
    Aplica a política do braço de cada proposta.
    cortes e faixas são dicionários por versão do score: {"v1": ..., "v2": ...}.
    Devolve uma linha por proposta com decisão, limite, taxa e se contratou.
    """
    out = pd.DataFrame(index=df.index)
    out["id_proposta"] = df["id_proposta"]
    out["grupo_teste"] = df["grupo_teste"]
    out["score_versao"] = np.where(df["grupo_teste"] == "DESAFIANTE", "v2", "v1")
    out["score_decisao"] = np.where(df["grupo_teste"] == "DESAFIANTE", df["score_v2"], df["score_v1"])
    out["corte_aplicado"] = out["score_versao"].map(cortes)

    motivo = passa_regras_politica(df, idade_minima, max_restricoes)
    abaixo = (motivo == "") & (out["score_decisao"] < out["corte_aplicado"])
    motivo[abaixo] = "SCORE_ABAIXO_CORTE"
    out["motivo_reprovacao"] = motivo.where(motivo != "", None)
    out["decisao"] = np.where(motivo == "", "APROVADO", "REPROVADO")
    aprovado = out["decisao"] == "APROVADO"

    tabela = pd.DataFrame(faixas["v1"], columns=["faixa", "score_min", "mult_limite", "taxa_am", "pct_contrata"])
    tabela = tabela.set_index("faixa")  # limite, taxa e conversão por faixa são iguais nas duas versões
    faixa = np.full(len(out), None, dtype=object)
    for versao, lista in faixas.items():
        sel = (out["score_versao"] == versao).to_numpy()
        faixa[sel] = faixa_de_risco(out.loc[sel, "score_decisao"].to_numpy(), lista)
    out["faixa_risco"] = np.where(aprovado, faixa, None)

    mult = out["faixa_risco"].map(tabela["mult_limite"])
    limite = (df["faturamento_mensal"] * mult).round(-2)
    out["valor_aprovado"] = np.where(aprovado, np.minimum(df["valor_solicitado"], limite), np.nan)
    out["taxa_am"] = np.where(aprovado, out["faixa_risco"].map(tabela["taxa_am"]), np.nan)

    # nem todo aprovado contrata (conversão menor nas faixas mais caras)
    prob = out["faixa_risco"].map(tabela["pct_contrata"]).fillna(0).to_numpy()
    out["contratou"] = (aprovado.to_numpy() & (rng.random(len(out)) < prob)).astype(int)
    return out
