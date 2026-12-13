"""
Monta o banco do projeto do zero:

  1. gera a amostra histórica e desenvolve os scorecards v1 e v2;
  2. calibra o corte do v2 num mês em modo sombra;
  3. gera as propostas do período de teste, sorteia o braço e decide;
  4. simula o desempenho mensal dos contratos até a data-base;
  5. grava tudo no SQLite (dados/credito_ab.db).

Uso:
    python executar_pipeline.py
"""
import sys
import time

import numpy as np
import pandas as pd

import config as C
from src import banco
from src.desempenho import simular_contratos
from src.experimento import calibrar_corte_v2, calibrar_faixas_v2, decidir, sortear_braco
from src.gerar_dados import adicionar_recorrentes, gerar_empresas, sortear_resultado
from src.scorecard import Scorecard, gini, ks


def etapa(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main() -> None:
    rng = np.random.default_rng(C.SEMENTE)
    C.PASTA_DADOS.mkdir(exist_ok=True)

    # ------------------------------------------------------------------ 1. scorecards
    etapa("Gerando amostra histórica e desenvolvendo os scorecards")
    dev = gerar_empresas(rng, C.QTD_DEV, C.DEV_INICIO, C.DEV_FIM, prefixo_id="HIST")
    dev["mau"] = sortear_resultado(rng, dev["pd_verdadeira"].to_numpy())
    # Simplificação didática: na vida real só conhecemos o desempenho de quem
    # foi aprovado e seria preciso fazer inferência de rejeitados.
    dev["amostra"] = np.where(rng.random(len(dev)) < 0.7, "treino", "validacao")
    treino = dev[dev["amostra"] == "treino"]
    valid = dev[dev["amostra"] == "validacao"]

    params_sc = dict(qtd_faixas=C.QTD_FAIXAS_WOE, pdo=C.PDO, score_ref=C.SCORE_REFERENCIA,
                     odds_ref=C.ODDS_REFERENCIA, score_min=C.SCORE_MIN, score_max=C.SCORE_MAX)
    v1 = Scorecard("v1", C.VARIAVEIS_V1, **params_sc).ajustar(treino, treino["mau"])
    v2 = Scorecard("v2", C.VARIAVEIS_V2, **params_sc).ajustar(treino, treino["mau"])
    dev["score_v1"], dev["score_v2"] = v1.pontuar(dev), v2.pontuar(dev)
    for sc in (v1, v2):
        s = dev.loc[dev["amostra"] == "validacao", f"score_{sc.nome}"]
        print(f"    {sc.nome}: Gini {gini(s, valid['mau']):.3f} | KS {ks(s, valid['mau']):.3f} (validação)")

    # ------------------------------------------------------------------ 2. calibração
    etapa("Calibrando o corte do v2 (mês em modo sombra)")
    calib = gerar_empresas(rng, C.QTD_CALIBRACAO, C.CALIBRACAO_INICIO, C.CALIBRACAO_FIM, prefixo_id="CAL")
    calib["score_v1"], calib["score_v2"] = v1.pontuar(calib), v2.pontuar(calib)
    corte_v2, tx_v1, tx_v2 = calibrar_corte_v2(calib, C.CORTE_V1, C.IDADE_MINIMA_MESES, C.MAX_RESTRICOES_BUREAU)
    print(f"    corte v1 = {C.CORTE_V1} (aprova {tx_v1:.1%}) | corte v2 = {corte_v2} (aprova {tx_v2:.1%})")
    faixas = {"v1": C.FAIXAS,
              "v2": calibrar_faixas_v2(calib, C.FAIXAS, C.CORTE_V1, corte_v2,
                                       C.IDADE_MINIMA_MESES, C.MAX_RESTRICOES_BUREAU)}
    print("    faixas v1:", {f[0]: f[1] for f in faixas["v1"]}, "| faixas v2:", {f[0]: f[1] for f in faixas["v2"]})

    # ------------------------------------------------------------------ 3. teste A/B
    etapa("Gerando propostas do período de teste e sorteando os braços")
    meses = pd.period_range(C.TESTE_INICIO, C.TESTE_FIM, freq="M")
    partes, proximo_id = [], 1
    for mes in meses:
        sazonal = 1 + 0.12 * np.sin(2 * np.pi * (mes.month - 3) / 12)  # mais pedidos no fim do ano
        qtd = int(C.PROPOSTAS_POR_MES * sazonal)
        partes.append(gerar_empresas(rng, qtd, mes.start_time.date(), mes.end_time.date(),
                                     prefixo_id="EMP", id_inicial=proximo_id))
        proximo_id += qtd
    prop = pd.concat(partes, ignore_index=True)
    prop = adicionar_recorrentes(rng, prop, C.PCT_RECORRENTES, C.TESTE_FIM)
    prop["id_proposta"] = [f"PRP-{i:07d}" for i in range(1, len(prop) + 1)]
    prop["grupo_teste"] = [sortear_braco(e, C.SAL_RANDOMIZACAO, C.PCT_DESAFIANTE,
                                         C.BRACO_CAMPEAO, C.BRACO_DESAFIANTE) for e in prop["id_empresa"]]
    prop["score_v1"], prop["score_v2"] = v1.pontuar(prop), v2.pontuar(prop)

    dec = decidir(prop, {"v1": C.CORTE_V1, "v2": corte_v2}, faixas,
                  C.IDADE_MINIMA_MESES, C.MAX_RESTRICOES_BUREAU, rng)
    print(f"    {len(prop):,} propostas | {prop['id_empresa'].nunique():,} empresas | "
          f"aprovação {(dec['decisao'] == 'APROVADO').mean():.1%}")

    # ------------------------------------------------------------------ 4. desempenho
    etapa("Simulando o desempenho mensal até a data-base")
    contr = prop.join(dec[["valor_aprovado", "taxa_am", "contratou"]])
    contr = contr[contr["contratou"] == 1].copy()
    contr["data_liberacao"] = contr["data_proposta"] + pd.to_timedelta(rng.integers(0, 6, len(contr)), unit="D")
    contr = contr[contr["data_liberacao"] <= pd.Timestamp(C.DATA_BASE)]
    contr["id_contrato"] = [f"CTR-{i:07d}" for i in range(1, len(contr) + 1)]
    contr["valor_liberado"] = contr["valor_aprovado"]
    contr, desemp = simular_contratos(contr, pd.Timestamp(C.DATA_BASE), rng)
    print(f"    {len(contr):,} contratos | {len(desemp):,} linhas de desempenho")

    # ------------------------------------------------------------------ 5. gravação
    etapa(f"Gravando no SQLite: {C.CAMINHO_BANCO.relative_to(C.RAIZ)}")
    if C.CAMINHO_BANCO.exists():
        C.CAMINHO_BANCO.unlink()
    con = banco.conectar()
    banco.criar_estrutura(con)
    data = lambda s: pd.to_datetime(s).dt.strftime("%Y-%m-%d")

    pd.DataFrame([{
        "id_experimento": C.NOME_EXPERIMENTO, "data_inicio": str(C.TESTE_INICIO), "data_fim": str(C.TESTE_FIM),
        "data_base": str(C.DATA_BASE), "pct_desafiante": C.PCT_DESAFIANTE,
        "sal_randomizacao": C.SAL_RANDOMIZACAO, "corte_v1": C.CORTE_V1, "corte_v2": corte_v2,
        "taxa_aprov_calibracao_v1": round(tx_v1, 4), "taxa_aprov_calibracao_v2": round(tx_v2, 4),
        "mob_maturacao": C.MOB_MATURACAO, "dias_atraso_mau": C.DIAS_ATRASO_MAU,
    }]).to_sql("experimento", con, if_exists="append", index=False)

    pd.DataFrame(
        [(versao, *f) for versao, lista in faixas.items() for f in lista],
        columns=["versao", "faixa", "score_min", "mult_limite", "taxa_am", "pct_contrata"],
    ).assign(score_min=lambda t: t.apply(
        lambda r: (C.CORTE_V1 if r["versao"] == "v1" else corte_v2) if r["score_min"] == 0 else r["score_min"], axis=1)
    ).to_sql("politica_faixas", con, if_exists="append", index=False)

    empresas = prop.drop_duplicates("id_empresa")
    empresas[["id_empresa", "porte", "setor", "regiao"]].to_sql("empresas", con, if_exists="append", index=False)
    empresas.assign(id_experimento=C.NOME_EXPERIMENTO)[["id_empresa", "id_experimento", "grupo_teste"]].to_sql(
        "atribuicao", con, if_exists="append", index=False)

    colunas_prop = ["id_proposta", "id_empresa", "data_proposta", "mes_proposta", "idade_empresa_meses",
                    "faturamento_mensal", "restricoes_bureau", "consultas_90d", "endividamento_pct",
                    "socio_com_restricao", "regularidade_recebimentos", "tendencia_faturamento_6m",
                    "valor_solicitado", "prazo_meses"]
    prop_sql = prop.assign(data_proposta=data(prop["data_proposta"]),
                           mes_proposta=prop["data_proposta"].dt.strftime("%Y-%m"))
    prop_sql[colunas_prop].to_sql("propostas", con, if_exists="append", index=False)
    prop[["id_proposta", "score_v1", "score_v2"]].to_sql("scores", con, if_exists="append", index=False)
    dec.to_sql("decisoes", con, if_exists="append", index=False)

    contr.assign(data_liberacao=data(contr["data_liberacao"]),
                 safra=contr["data_liberacao"].dt.strftime("%Y-%m"))[
        ["id_contrato", "id_proposta", "data_liberacao", "safra", "valor_liberado", "taxa_am", "prazo_meses"]
    ].to_sql("contratos", con, if_exists="append", index=False)
    desemp.assign(data_ref=data(desemp["data_ref"]))[
        ["id_contrato", "mob", "data_ref", "dias_atraso", "saldo_devedor"]
    ].to_sql("desempenho_mensal", con, if_exists="append", index=False)

    pontos = []
    for sc in (v1, v2):
        t = sc.tabela_woe.assign(versao=sc.nome)
        pontos.append(t[["versao", "variavel", "faixa", "qtd", "taxa_mau", "woe", "iv_parcial", "pontos"]])
    pd.concat(pontos).to_sql("scorecard_pontos", con, if_exists="append", index=False)
    dev[["id_empresa", "amostra", "score_v1", "score_v2", "mau"]].to_sql(
        "base_desenvolvimento", con, if_exists="append", index=False)

    con.commit()
    con.close()
    etapa("Pronto.")


if __name__ == "__main__":
    sys.exit(main())
