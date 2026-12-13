"""
Estatística e regras de decisão do teste A/B.

Cada função responde a uma pergunta do plano do experimento
(docs/plano_do_experimento.md). As consultas SQL buscam os números; aqui
fazemos os testes e juntamos tudo numa decisão.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (confint_proportions_2indep,
                                          proportion_effectsize,
                                          proportions_ztest)

import config as C
from src import banco
from src.scorecard import gini, psi


# ---------------------------------------------------------------- planejamento
def tamanho_amostra(taxa_base: float = C.TAXA_MAU_REFERENCIA, mde_pp: float = C.MDE_PP,
                    alfa: float = C.ALFA, poder: float = C.PODER,
                    pct_desafiante: int = C.PCT_DESAFIANTE) -> dict:
    """
    Quantos contratos MADUROS precisamos em cada braço para enxergar uma queda
    de 'mde_pp' pontos percentuais na taxa de maus, com divisão desigual.
    """
    taxa_alvo = taxa_base - mde_pp / 100
    h = proportion_effectsize(taxa_base, taxa_alvo)  # tamanho de efeito de Cohen
    razao = (100 - pct_desafiante) / pct_desafiante   # campeão / desafiante
    n_desafiante = NormalIndPower().solve_power(effect_size=h, alpha=alfa, power=poder,
                                                ratio=razao, alternative="two-sided")
    n_desafiante = int(np.ceil(n_desafiante))
    return {
        "taxa_base": taxa_base, "taxa_alvo": taxa_alvo, "efeito_h": h,
        "n_desafiante": n_desafiante, "n_campeao": int(np.ceil(n_desafiante * razao)),
        "n_total": int(np.ceil(n_desafiante * (1 + razao))),
    }


def poder_observado(taxa_base: float, mde_pp: float, n_desafiante: int, n_campeao: int,
                    alfa: float = C.ALFA) -> float:
    h = proportion_effectsize(taxa_base, taxa_base - mde_pp / 100)
    return float(NormalIndPower().power(effect_size=h, nobs1=n_desafiante, alpha=alfa,
                                        ratio=n_campeao / n_desafiante))


# ---------------------------------------------------------------- integridade
def teste_srm(qtd_campeao: int, qtd_desafiante: int, pct_desafiante: int = C.PCT_DESAFIANTE) -> dict:
    """Qui-quadrado: a divisão observada é compatível com o desenho?"""
    total = qtd_campeao + qtd_desafiante
    esperado = [total * (100 - pct_desafiante) / 100, total * pct_desafiante / 100]
    qui2, p = stats.chisquare([qtd_campeao, qtd_desafiante], f_exp=esperado)
    return {"qui2": float(qui2), "p_valor": float(p), "alarme": bool(p < C.LIMIAR_SRM_P)}


def balanceamento(con, data_base: str | None = None) -> pd.DataFrame:
    """
    Diferença padronizada (SMD) de cada característica entre os braços.
    |SMD| < 0,10 = braços comparáveis (a randomização funcionou).
    """
    sql = """
        SELECT a.grupo_teste, e.porte, e.setor, p.*
        FROM propostas p
        JOIN empresas e   ON e.id_empresa = p.id_empresa
        JOIN atribuicao a ON a.id_empresa = p.id_empresa
        WHERE p.data_proposta <= COALESCE(:data_base, (SELECT data_base FROM experimento))
    """
    df = pd.read_sql_query(sql, con, params={"data_base": data_base})
    df["log_faturamento"] = np.log(df["faturamento_mensal"])
    numericas = ["idade_empresa_meses", "log_faturamento", "restricoes_bureau", "consultas_90d",
                 "endividamento_pct", "socio_com_restricao", "regularidade_recebimentos",
                 "tendencia_faturamento_6m", "valor_solicitado", "prazo_meses"]
    dummies = pd.get_dummies(df[["porte", "setor"]], prefix_sep="=").astype(float)
    base = pd.concat([df[numericas], dummies], axis=1)
    camp = base[df["grupo_teste"] == C.BRACO_CAMPEAO]
    desa = base[df["grupo_teste"] == C.BRACO_DESAFIANTE]
    smd = (desa.mean() - camp.mean()) / np.sqrt((desa.var() + camp.var()) / 2)
    return (pd.DataFrame({"media_campeao": camp.mean(), "media_desafiante": desa.mean(), "smd": smd})
            .assign(ok=lambda t: t["smd"].abs() < C.LIMIAR_SMD)
            .sort_values("smd", key=abs, ascending=False))


# ---------------------------------------------------------------- comparações
@dataclass
class ResultadoProporcao:
    taxa_campeao: float
    taxa_desafiante: float
    diferenca_pp: float
    ic95_pp: tuple
    z: float
    p_valor: float

    @property
    def significativo(self) -> bool:
        return self.p_valor < C.ALFA


def comparar_proporcoes(eventos_campeao: int, n_campeao: int,
                        eventos_desafiante: int, n_desafiante: int) -> ResultadoProporcao:
    """Teste z de duas proporções + IC 95% da diferença (desafiante - campeão)."""
    z, p = proportions_ztest([eventos_desafiante, eventos_campeao], [n_desafiante, n_campeao])
    lo, hi = confint_proportions_2indep(eventos_desafiante, n_desafiante, eventos_campeao, n_campeao,
                                        method="wald", compare="diff")
    t_c, t_d = eventos_campeao / n_campeao, eventos_desafiante / n_desafiante
    return ResultadoProporcao(t_c, t_d, 100 * (t_d - t_c), (100 * lo, 100 * hi), float(z), float(p))


def comparar_metrica(tabela: pd.DataFrame, metrica: str, coluna_eventos: str = "eventos",
                     coluna_n: str = "contratos") -> ResultadoProporcao:
    """Atalho para as linhas da consulta 06 ou 03."""
    t = tabela[tabela["metrica"] == metrica].set_index("grupo_teste")
    return comparar_proporcoes(int(t.loc[C.BRACO_CAMPEAO, coluna_eventos]), int(t.loc[C.BRACO_CAMPEAO, coluna_n]),
                               int(t.loc[C.BRACO_DESAFIANTE, coluna_eventos]), int(t.loc[C.BRACO_DESAFIANTE, coluna_n]))


# ---------------------------------------------------------------- ordenação dos scores
def gini_por_braco(con, data_base: str | None = None) -> pd.DataFrame:
    """
    Gini dos dois scores dentro de cada braço, só com contratos maduros.
    Atenção: cada braço só observa quem a própria política aprovou
    (população truncada), então o Gini aqui é menor que o do desenvolvimento.
    """
    base = banco.consultar(con, "11_base_resultado_financeiro.sql", data_base)
    sc = pd.read_sql_query("SELECT id_proposta, score_v1, score_v2 FROM scores", con)
    base = base.merge(sc, on="id_proposta")
    base["mau"] = (base["mob_default"] <= C.MOB_MATURACAO).astype(int)
    linhas = []
    for braco, g in base.groupby("grupo_teste"):
        linhas.append({"grupo_teste": braco, "contratos": len(g), "maus": int(g["mau"].sum()),
                       "gini_v1": gini(g["score_v1"], g["mau"]), "gini_v2": gini(g["score_v2"], g["mau"])})
    return pd.DataFrame(linhas)


def psi_scores(con, data_base: str | None = None) -> pd.DataFrame:
    """PSI de cada score: produção (propostas do teste) x desenvolvimento, por mês."""
    dev = pd.read_sql_query("SELECT score_v1, score_v2 FROM base_desenvolvimento", con)
    prod = pd.read_sql_query("""
        SELECT p.mes_proposta, s.score_v1, s.score_v2
        FROM propostas p JOIN scores s ON s.id_proposta = p.id_proposta
        WHERE p.data_proposta <= COALESCE(:data_base, (SELECT data_base FROM experimento))
    """, con, params={"data_base": data_base})
    linhas = []
    for mes, g in prod.groupby("mes_proposta"):
        linhas.append({"mes_proposta": mes,
                       "psi_v1": psi(dev["score_v1"].to_numpy(), g["score_v1"].to_numpy()),
                       "psi_v2": psi(dev["score_v2"].to_numpy(), g["score_v2"].to_numpy())})
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- resultado financeiro
def resultado_por_contrato(base: pd.DataFrame, custo_funding: float = C.CUSTO_FUNDING_AM,
                           lgd: float = C.LGD) -> pd.DataFrame:
    """
    Resultado projetado de cada contrato maduro (premissas fictícias):
      * quem não chegou a 90 dias: paga até o fim -> recebe todos os juros;
      * quem chegou a 90 dias no MOB k: parou de pagar no MOB k-2, perde
        LGD x saldo e paga funding sobre o saldo até o MOB k.
    resultado = juros recebidos - custo de funding - perda
    """
    out = base.copy()
    juros, funding, perda = [], [], []
    for v, i, n, k, saldo in out[["valor_liberado", "taxa_am", "prazo_meses",
                                  "mob_default", "saldo_no_default"]].itertuples(index=False):
        pmt = v * i / (1 - (1 + i) ** -n)
        t = np.arange(n + 1)
        saldos = np.maximum(v * (1 + i) ** t - pmt * ((1 + i) ** t - 1) / i, 0)  # saldo após t parcelas
        if pd.isna(k):
            juros.append(n * pmt - v)
            funding.append(saldos[:n].sum() * custo_funding)
            perda.append(0.0)
        else:
            k = int(k)
            pagas = max(k - 2 - 1, 0)  # parcelas pagas antes de parar
            juros.append((saldos[:pagas] * i).sum())
            saldos_vivos = np.concatenate([saldos[:pagas], np.repeat(saldos[pagas], max(k - pagas, 0))])
            funding.append(saldos_vivos.sum() * custo_funding)
            perda.append(lgd * saldo)
    out["juros"], out["funding"], out["perda"] = juros, funding, perda
    out["resultado"] = out["juros"] - out["funding"] - out["perda"]
    return out


def resultado_financeiro(con, data_base: str | None = None, n_bootstrap: int = 2000,
                         semente: int = C.SEMENTE) -> dict:
    """
    Duas leituras do resultado projetado (contratos maduros):

    1. MARGEM SOBRE O VOLUME LIBERADO = soma dos resultados / soma liberada.
       É a métrica de decisão: não depende do tamanho dos tickets nem do mix
       de porte, só da qualidade (perda) e do preço.
    2. RESULTADO POR PROPOSTA RECEBIDA = soma dos resultados / propostas.
       Mostra o efeito total no negócio (aprovação x ticket x margem), mas é
       muito ruidosa porque poucos contratos grandes de EPP pesam muito.
       Fica como leitura descritiva. Usa só propostas de meses cujos contratos
       já estão todos maduros.

    IC 95% das diferenças (desafiante - campeão) por bootstrap.
    """
    db = pd.Timestamp(data_base or pd.read_sql_query("SELECT data_base FROM experimento", con).iloc[0, 0])
    ultimo_mes = (db.to_period("M") - (C.MOB_MATURACAO + 1)).strftime("%Y-%m")
    rng = np.random.default_rng(semente)

    contratos = resultado_por_contrato(banco.consultar(con, "11_base_resultado_financeiro.sql", data_base))
    porte = pd.read_sql_query("SELECT p.id_proposta, e.porte FROM propostas p "
                              "JOIN empresas e ON e.id_empresa = p.id_empresa", con)
    contratos = contratos.merge(porte, on="id_proposta", how="left")

    # 1. margem sobre o volume liberado
    soma = contratos.groupby("grupo_teste")[["valor_liberado", "juros", "funding", "perda", "resultado"]].sum()
    margem = (soma[["juros", "funding", "perda", "resultado"]].div(soma["valor_liberado"], axis=0) * 100)
    margem["contratos"] = contratos.groupby("grupo_teste").size()
    por_porte = (contratos.groupby(["porte", "grupo_teste"])
                 .apply(lambda t: 100 * t["resultado"].sum() / t["valor_liberado"].sum(), include_groups=False)
                 .unstack())
    a = contratos.loc[contratos["grupo_teste"] == C.BRACO_CAMPEAO, ["resultado", "valor_liberado"]].to_numpy()
    b = contratos.loc[contratos["grupo_teste"] == C.BRACO_DESAFIANTE, ["resultado", "valor_liberado"]].to_numpy()
    difs_margem = []
    for _ in range(n_bootstrap):
        ia, ib = rng.integers(0, len(a), len(a)), rng.integers(0, len(b), len(b))
        difs_margem.append(100 * (b[ib, 0].sum() / b[ib, 1].sum() - a[ia, 0].sum() / a[ia, 1].sum()))

    # 2. resultado por proposta recebida
    propostas = pd.read_sql_query("""
        SELECT p.id_proposta, d.grupo_teste FROM propostas p
        JOIN decisoes d ON d.id_proposta = p.id_proposta
        WHERE p.mes_proposta <= :ultimo_mes
    """, con, params={"ultimo_mes": ultimo_mes})
    propostas = propostas.merge(contratos[["id_proposta", "resultado"]], on="id_proposta", how="left").fillna(0.0)
    pa = propostas.loc[propostas["grupo_teste"] == C.BRACO_CAMPEAO, "resultado"].to_numpy()
    pb = propostas.loc[propostas["grupo_teste"] == C.BRACO_DESAFIANTE, "resultado"].to_numpy()
    difs_prop = [rng.choice(pb, len(pb)).mean() - rng.choice(pa, len(pa)).mean() for _ in range(n_bootstrap)]

    return {
        "contratos": contratos, "margem": margem, "margem_por_porte": por_porte,
        "dif_margem_pp": float(margem.loc[C.BRACO_DESAFIANTE, "resultado"] - margem.loc[C.BRACO_CAMPEAO, "resultado"]),
        "ic95_margem_pp": (float(np.percentile(difs_margem, 2.5)), float(np.percentile(difs_margem, 97.5))),
        "ultimo_mes_proposta": ultimo_mes,
        "resultado_por_proposta": propostas.groupby("grupo_teste")["resultado"].agg(["mean", "size"])
                                           .rename(columns={"mean": "resultado_medio", "size": "propostas"}),
        "dif_por_proposta": float(pb.mean() - pa.mean()),
        "ic95_por_proposta": (float(np.percentile(difs_prop, 2.5)), float(np.percentile(difs_prop, 97.5))),
    }


def evolucao_leitura(con, datas_base: list[str]) -> pd.DataFrame:
    """
    Refaz a comparação da métrica primária em cada fechamento mensal, como se
    estivéssemos olhando o teste naquela data. Mostra o risco de decidir cedo.
    """
    plano = tamanho_amostra()
    linhas = []
    for db in datas_base:
        inad = banco.consultar(con, "06_inadimplencia_por_braco.sql", db)
        prim = inad[inad["metrica"].str.startswith("1.")].set_index("grupo_teste")
        if len(prim) < 2:
            continue
        r = comparar_metrica(inad, "1. Ever90 MOB6 (primária)")
        linhas.append({
            "data_base": db, "contratos_campeao": int(prim.loc[C.BRACO_CAMPEAO, "contratos"]),
            "contratos_desafiante": int(prim.loc[C.BRACO_DESAFIANTE, "contratos"]),
            "diferenca_pp": r.diferenca_pp, "ic_inf": r.ic95_pp[0], "ic_sup": r.ic95_pp[1], "p_valor": r.p_valor,
            "amostra_ok": (prim.loc[C.BRACO_DESAFIANTE, "contratos"] >= plano["n_desafiante"]
                           and prim.loc[C.BRACO_CAMPEAO, "contratos"] >= plano["n_campeao"]),
        })
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- decisão
def avaliar_teste(con, data_base: str | None = None) -> dict:
    """Roda todas as checagens do plano e devolve o veredito com as evidências."""
    divisao = banco.consultar(con, "01_divisao_srm.sql", data_base).set_index("grupo_teste")
    srm = teste_srm(int(divisao.loc[C.BRACO_CAMPEAO, "empresas"]), int(divisao.loc[C.BRACO_DESAFIANTE, "empresas"]))
    integridade = banco.consultar(con, "02_integridade.sql", data_base)
    smd = balanceamento(con, data_base)
    funil = banco.consultar(con, "03_aprovacao_por_braco.sql", data_base).set_index("grupo_teste")
    inad = banco.consultar(con, "06_inadimplencia_por_braco.sql", data_base)
    mix = banco.consultar(con, "10_guardrails_mix.sql", data_base)
    plano = tamanho_amostra()

    aprov = comparar_proporcoes(int(funil.loc[C.BRACO_CAMPEAO, "aprovadas"]), int(funil.loc[C.BRACO_CAMPEAO, "propostas"]),
                                int(funil.loc[C.BRACO_DESAFIANTE, "aprovadas"]), int(funil.loc[C.BRACO_DESAFIANTE, "propostas"]))
    ticket_dif_pct = 100 * (funil.loc[C.BRACO_DESAFIANTE, "ticket_medio_aprovado"]
                            / funil.loc[C.BRACO_CAMPEAO, "ticket_medio_aprovado"] - 1)

    primaria = inad[inad["metrica"].str.startswith("1.")].set_index("grupo_teste")
    n_maduro_desaf = int(primaria["contratos"].get(C.BRACO_DESAFIANTE, 0))
    n_maduro_camp = int(primaria["contratos"].get(C.BRACO_CAMPEAO, 0))
    tem_maduro = n_maduro_desaf > 0 and n_maduro_camp > 0
    mau = comparar_metrica(inad, "1. Ever90 MOB6 (primária)") if tem_maduro else None
    fpd = comparar_metrica(inad, "3. FPD30 (antecipada)")
    financeiro = resultado_financeiro(con, data_base) if tem_maduro else None

    checks = {
        "Sem SRM (p >= 0,001)": not srm["alarme"],
        "Integridade sem problemas": int(integridade["qtd_problemas"].sum()) == 0,
        "Braços balanceados (SMD abaixo de 0,10)": bool(smd["ok"].all()),
        "Amostra madura suficiente": n_maduro_desaf >= plano["n_desafiante"] and n_maduro_camp >= plano["n_campeao"],
        "Ever90 MOB6 menor e significativo": bool(mau is not None and mau.diferenca_pp < 0 and mau.significativo),
        "Guardrail aprovação (±2 p.p.)": abs(aprov.diferenca_pp) <= C.GUARDRAIL_APROVACAO_PP,
        "Guardrail ticket (±10%)": abs(ticket_dif_pct) <= C.GUARDRAIL_TICKET_PCT,
        "Guardrail mix de porte (±5 p.p.)": bool((mix["diferenca_pp"].abs() <= C.GUARDRAIL_MIX_PORTE_PP).all()),
        "Margem sobre volume não pior": bool(financeiro is not None and financeiro["dif_margem_pp"] >= 0),
    }

    if not (checks["Sem SRM (p >= 0,001)"] and checks["Integridade sem problemas"]):
        veredito = "INVESTIGAR: o experimento tem falha de execução; não leia os resultados ainda."
    elif not checks["Amostra madura suficiente"]:
        veredito = ("AGUARDAR MATURAÇÃO: ainda não há contratos maduros suficientes. "
                    "Acompanhe os indicadores antecipados (FPD30) e os guardrails.")
    elif all(checks.values()):
        veredito = "PROMOVER O DESAFIANTE (v2) a campeão, com rollout gradual."
    elif mau is not None and mau.diferenca_pp > 0 and mau.significativo:
        veredito = "ENCERRAR O DESAFIANTE: o v2 piorou a inadimplência."
    else:
        veredito = "MANTER O CAMPEÃO (v1): o v2 não cumpriu todos os critérios."

    return {"data_base": data_base, "srm": srm, "divisao": divisao, "integridade": integridade,
            "balanceamento": smd, "funil": funil, "aprovacao": aprov, "ticket_dif_pct": float(ticket_dif_pct),
            "inadimplencia": inad, "mau": mau, "fpd": fpd, "mix": mix, "financeiro": financeiro,
            "plano": plano, "n_maduro": (n_maduro_camp, n_maduro_desaf), "checks": checks, "veredito": veredito}
