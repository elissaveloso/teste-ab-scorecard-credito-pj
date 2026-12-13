"""
Scorecard de crédito "clássico": faixas -> WoE -> regressão logística -> pontos.

Passo a passo do que a classe faz:
  1. Quebra cada variável em faixas (numéricas por quantil; discretas por valor).
  2. Calcula o WoE (Weight of Evidence) de cada faixa:
        WoE = ln( %bons na faixa / %maus na faixa )
     WoE positivo = faixa mais segura que a média.
  3. Ajusta uma regressão logística usando os WoE como variáveis.
  4. Converte o resultado em pontos com a escala PDO:
        score = offset + fator * ln(odds de ser bom)
        fator = PDO / ln(2)
     Assim, a cada PDO pontos a chance de ser bom pagador dobra.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score

SUAVIZACAO = 0.5  # evita divisão por zero em faixas sem maus ou sem bons


@dataclass
class Faixas:
    """Como uma variável é quebrada em faixas."""
    tipo: str                      # "numerica" ou "discreta"
    limites: list = field(default_factory=list)   # para numéricas
    valores: list = field(default_factory=list)   # para discretas
    teto: object = None            # discretas inteiras: valores >= teto viram "teto+"


def _definir_faixas(serie: pd.Series, qtd_faixas: int) -> Faixas:
    """Escolhe as faixas de uma variável olhando só a base de treino."""
    if not pd.api.types.is_numeric_dtype(serie):  # texto (porte, setor...)
        return Faixas(tipo="discreta", valores=sorted(serie.unique()))

    # inteiros com poucos valores (ex.: nº de restrições) -> uma faixa por valor,
    # juntando a cauda rara (menos de 5% da base) em "k+"
    if pd.api.types.is_integer_dtype(serie) and serie.nunique() <= 12:
        freq = serie.value_counts(normalize=True).sort_index()
        cauda = freq[::-1].cumsum()[::-1]  # % da base com valor >= v
        candidatos = cauda[cauda < 0.05].index
        teto = int(candidatos.min()) if len(candidatos) else None
        if teto is not None and teto == freq.index.min():
            teto = None
        valores = sorted(v for v in freq.index if teto is None or v < teto)
        return Faixas(tipo="discreta", valores=valores, teto=teto)

    quantis = np.linspace(0, 1, qtd_faixas + 1)[1:-1]
    cortes = np.unique(np.quantile(serie, quantis))
    return Faixas(tipo="numerica", limites=[-np.inf, *cortes.tolist(), np.inf])


def _aplicar_faixas(serie: pd.Series, faixas: Faixas) -> pd.Series:
    """Devolve o rótulo da faixa de cada valor."""
    if faixas.tipo == "numerica":
        return pd.cut(serie, bins=faixas.limites, right=True).astype(str)
    if faixas.teto is not None:
        return serie.where(serie < faixas.teto, faixas.teto).map(
            lambda v: f"{faixas.teto}+" if v == faixas.teto else str(v)
        )
    return serie.astype(str)


class Scorecard:
    def __init__(self, nome: str, variaveis: list[str], qtd_faixas: int,
                 pdo: float, score_ref: float, odds_ref: float,
                 score_min: int = 0, score_max: int = 1000):
        self.nome = nome
        self.variaveis = variaveis
        self.qtd_faixas = qtd_faixas
        self.fator = pdo / np.log(2)
        self.offset = score_ref - self.fator * np.log(odds_ref)
        self.score_min, self.score_max = score_min, score_max
        self.faixas: dict[str, Faixas] = {}
        self.tabela_woe: pd.DataFrame | None = None
        self.modelo = None

    # ------------------------------------------------------------------ treino
    def ajustar(self, df: pd.DataFrame, mau: pd.Series) -> "Scorecard":
        linhas = []
        for var in self.variaveis:
            self.faixas[var] = _definir_faixas(df[var], self.qtd_faixas)
            rotulos = _aplicar_faixas(df[var], self.faixas[var])
            tab = pd.DataFrame({"faixa": rotulos, "mau": mau.values}).groupby("faixa")["mau"].agg(
                qtd="size", maus="sum"
            )
            tab["bons"] = tab["qtd"] - tab["maus"]
            dist_bons = (tab["bons"] + SUAVIZACAO) / (tab["bons"].sum() + SUAVIZACAO)
            dist_maus = (tab["maus"] + SUAVIZACAO) / (tab["maus"].sum() + SUAVIZACAO)
            tab["taxa_mau"] = tab["maus"] / tab["qtd"]
            tab["woe"] = np.log(dist_bons / dist_maus)
            tab["iv_parcial"] = (dist_bons - dist_maus) * tab["woe"]
            tab["variavel"] = var
            linhas.append(tab.reset_index())
        self.tabela_woe = pd.concat(linhas, ignore_index=True)

        X = sm.add_constant(self._matriz_woe(df))
        self.modelo = sm.Logit(mau.values, X).fit(disp=False)
        self._montar_tabela_pontos()
        return self

    def _matriz_woe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Troca cada valor pelo WoE da faixa em que ele cai."""
        colunas = {}
        for var in self.variaveis:
            rotulos = _aplicar_faixas(df[var], self.faixas[var])
            mapa = self.tabela_woe.loc[self.tabela_woe["variavel"] == var].set_index("faixa")["woe"]
            colunas[var] = rotulos.map(mapa).fillna(0.0).to_numpy()  # faixa nova = WoE neutro
        return pd.DataFrame(colunas, index=df.index)

    def _montar_tabela_pontos(self):
        """Pontos de cada faixa: o score final é a soma dos pontos das variáveis."""
        b0 = self.modelo.params["const"]
        k = len(self.variaveis)
        tab = self.tabela_woe.copy()
        tab["coeficiente"] = tab["variavel"].map(self.modelo.params)
        # a regressão estima ln(odds de ser MAU); o score usa ln(odds de ser BOM)
        tab["pontos"] = (
            self.offset / k - self.fator * (tab["coeficiente"] * tab["woe"] + b0 / k)
        ).round(1)
        self.tabela_woe = tab

    # ------------------------------------------------------------------ uso
    def pontuar(self, df: pd.DataFrame) -> np.ndarray:
        """Score inteiro entre score_min e score_max (maior = menor risco)."""
        X = sm.add_constant(self._matriz_woe(df), has_constant="add")
        logit_mau = X.to_numpy() @ self.modelo.params.to_numpy()
        score = self.offset - self.fator * logit_mau
        return np.clip(np.round(score), self.score_min, self.score_max).astype(int)

    def iv_por_variavel(self) -> pd.Series:
        return self.tabela_woe.groupby("variavel")["iv_parcial"].sum().sort_values(ascending=False)


# ---------------------------------------------------------------------- métricas
def gini(score: np.ndarray, mau: np.ndarray) -> float:
    """Gini = 2*AUC - 1. Score maior deve significar menos risco."""
    return 2 * roc_auc_score(mau, -np.asarray(score)) - 1


def ks(score: np.ndarray, mau: np.ndarray) -> float:
    """Maior distância entre as distribuições acumuladas de bons e maus."""
    d = pd.DataFrame({"score": score, "mau": mau}).sort_values("score")
    acum_maus = d["mau"].cumsum() / d["mau"].sum()
    acum_bons = (1 - d["mau"]).cumsum() / (1 - d["mau"]).sum()
    return float((acum_maus - acum_bons).abs().max())


def psi(esperado: np.ndarray, atual: np.ndarray, qtd_faixas: int = 10) -> float:
    """
    Population Stability Index: quanto a distribuição do score mudou.
    Faixas definidas pelos decis da base esperada (desenvolvimento).
    """
    cortes = np.unique(np.quantile(esperado, np.linspace(0, 1, qtd_faixas + 1)[1:-1]))
    limites = [-np.inf, *cortes, np.inf]
    p_esp = np.histogram(esperado, bins=limites)[0] / len(esperado)
    p_atu = np.histogram(atual, bins=limites)[0] / len(atual)
    p_esp, p_atu = np.clip(p_esp, 1e-6, None), np.clip(p_atu, 1e-6, None)
    return float(np.sum((p_atu - p_esp) * np.log(p_atu / p_esp)))
