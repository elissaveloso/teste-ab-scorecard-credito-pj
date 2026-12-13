"""
Testes automáticos. Rodar com:  python -m pytest -q

Os de banco montam o SQLite na primeira vez (cerca de 10 segundos).
Os de consistência recalculam em pandas, direto das tabelas brutas, os
números que as consultas SQL entregam — se SQL e pandas divergirem, um dos
dois está errado.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config as C  # noqa: E402
from src import banco  # noqa: E402
from src.experimento import sortear_braco  # noqa: E402
from src.scorecard import Scorecard, gini  # noqa: E402


# --------------------------------------------------------------- sorteio
def test_sorteio_e_deterministico():
    assert sortear_braco("EMP-0000042", "SAL", 20) == sortear_braco("EMP-0000042", "SAL", 20)


def test_sorteio_respeita_a_proporcao():
    bracos = [sortear_braco(f"EMP-{i:07d}", "SAL", 20) for i in range(50_000)]
    assert abs(np.mean([b == "DESAFIANTE" for b in bracos]) - 0.20) < 0.01


def test_sal_diferente_gera_sorteio_diferente():
    a = [sortear_braco(f"EMP-{i:07d}", "SAL-A", 20) for i in range(5_000)]
    b = [sortear_braco(f"EMP-{i:07d}", "SAL-B", 20) for i in range(5_000)]
    assert np.mean([x != y for x, y in zip(a, b)]) > 0.2


# --------------------------------------------------------------- scorecard
def _base_sintetica(n=8_000, semente=1):
    rng = np.random.default_rng(semente)
    df = pd.DataFrame({"x": rng.normal(size=n), "cat": rng.choice(["a", "b", "c"], n),
                       "k": rng.poisson(1.0, n)})
    logit = -2 + 1.2 * df["x"] + df["cat"].map({"a": 0, "b": 0.5, "c": 1.0}) + 0.3 * df["k"]
    df["mau"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return df


def test_soma_dos_pontos_e_igual_ao_score():
    df = _base_sintetica()
    sc = Scorecard("t", ["x", "cat", "k"], qtd_faixas=5, pdo=50, score_ref=600, odds_ref=30,
                   score_min=-10_000, score_max=10_000).ajustar(df, df["mau"])
    from src.scorecard import _aplicar_faixas
    soma = np.zeros(len(df))
    for var in sc.variaveis:
        rot = _aplicar_faixas(df[var], sc.faixas[var])
        mapa = sc.tabela_woe.query("variavel == @var").set_index("faixa")["pontos"]
        soma += rot.map(mapa).to_numpy()
    assert np.max(np.abs(soma - sc.pontuar(df))) <= 1.0  # diferença só de arredondamento


def test_score_maior_significa_menos_risco():
    df = _base_sintetica()
    sc = Scorecard("t", ["x", "cat", "k"], 5, 50, 600, 30).ajustar(df, df["mau"])
    assert gini(sc.pontuar(df), df["mau"]) > 0.3


# --------------------------------------------------------------- banco
@pytest.fixture(scope="module")
def con():
    if not C.CAMINHO_BANCO.exists():
        import executar_pipeline
        executar_pipeline.main()
    conexao = banco.conectar()
    yield conexao
    conexao.close()


def test_integridade_sem_problemas(con):
    assert banco.consultar(con, "02_integridade.sql")["qtd_problemas"].sum() == 0


def test_aprovacao_sql_igual_pandas(con):
    sql = banco.consultar(con, "03_aprovacao_por_braco.sql").set_index("grupo_teste")["taxa_aprovacao"]
    d = pd.read_sql_query("SELECT grupo_teste, decisao FROM decisoes", con)
    pandas = d.assign(ap=d["decisao"].eq("APROVADO")).groupby("grupo_teste")["ap"].mean()
    assert np.allclose(sql.sort_index(), pandas.sort_index(), atol=1e-4)


def test_ever90_mob6_sql_igual_pandas(con):
    sql = banco.consultar(con, "06_inadimplencia_por_braco.sql")
    sql = sql[sql["metrica"].str.startswith("1.")].set_index("grupo_teste")

    data_base = pd.Timestamp(pd.read_sql_query("SELECT data_base FROM experimento", con).iloc[0, 0])
    c = pd.read_sql_query("SELECT c.id_contrato, c.data_liberacao, d.grupo_teste FROM contratos c "
                          "JOIN decisoes d USING (id_proposta)", con)
    lib = pd.to_datetime(c["data_liberacao"])
    c["mob_atual"] = (data_base.year * 12 + data_base.month) - (lib.dt.year * 12 + lib.dt.month)
    m = pd.read_sql_query("SELECT id_contrato, mob, dias_atraso FROM desempenho_mensal", con)
    maus = m[(m["mob"] <= 6) & (m["dias_atraso"] >= 90)]["id_contrato"].unique()
    maduros = c[c["mob_atual"] >= 6].assign(mau=lambda t: t["id_contrato"].isin(maus))
    pandas = maduros.groupby("grupo_teste").agg(contratos=("mau", "size"), eventos=("mau", "sum"))

    assert (sql["contratos"] == pandas["contratos"]).all()
    assert (sql["eventos"] == pandas["eventos"]).all()


def test_swap_set_conta_todas_as_elegiveis(con):
    sw = banco.consultar(con, "09_swap_set.sql")
    elegiveis = pd.read_sql_query(
        "SELECT COUNT(*) FROM decisoes WHERE COALESCE(motivo_reprovacao, '') "
        "NOT IN ('IDADE_MINIMA', 'RESTRICOES_BUREAU')", con).iloc[0, 0]
    assert sw["propostas_elegiveis"].sum() == elegiveis


def test_cada_braco_decidiu_so_com_o_proprio_score(con):
    d = pd.read_sql_query("SELECT d.grupo_teste, d.score_decisao, s.score_v1, s.score_v2 "
                          "FROM decisoes d JOIN scores s USING (id_proposta)", con)
    camp = d[d["grupo_teste"] == "CAMPEAO"]
    desa = d[d["grupo_teste"] == "DESAFIANTE"]
    assert (camp["score_decisao"] == camp["score_v1"]).all()
    assert (desa["score_decisao"] == desa["score_v2"]).all()
