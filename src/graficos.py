"""
Gráficos do projeto (matplotlib). Cada função devolve a figura e salva o PNG
em imagens/, que o README usa.

Padrão visual: campeão sempre azul, desafiante sempre laranja; grade clara,
legenda quando há duas séries e rótulos só nos números que importam.
"""
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

import config as C

COR = {C.BRACO_CAMPEAO: "#257de0", C.BRACO_DESAFIANTE: "#f47230", "v1": "#257de0", "v2": "#f47230"}
NOME = {C.BRACO_CAMPEAO: "Campeão (score v1)", C.BRACO_DESAFIANTE: "Desafiante (score v2)",
        "v1": "Score v1 (atual)", "v2": "Score v2 (novo)"}
TEXTO, TEXTO_2, GRADE = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO_2, "xtick.color": TEXTO_2, "ytick.color": TEXTO_2,
    "axes.titlecolor": TEXTO, "text.color": TEXTO, "axes.grid": True, "grid.color": GRADE,
    "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "font.size": 10.5, "legend.frameon": False, "lines.linewidth": 2, "axes.axisbelow": True,
})


def _pct(ax, eixo="y", casas=0):
    fmt = mtick.FuncFormatter(lambda v, _: f"{100 * v:.{casas}f}%".replace(".", ","))
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(fmt)


def _rodape(fig, texto="Dados fictícios, gerados por simulação."):
    """Nota de rodapé posicionada logo abaixo de tudo o que o eixo desenha."""
    fig.canvas.draw()
    ax = fig.axes[0]
    caixa = ax.get_tightbbox(fig.canvas.get_renderer()).transformed(fig.transFigure.inverted())
    fig.text(caixa.x0, caixa.y0 - 0.02, texto, color=TEXTO_2, fontsize=8.5, ha="left", va="top")


def _salvar(fig, nome):
    C.PASTA_IMAGENS.mkdir(exist_ok=True)
    fig.savefig(C.PASTA_IMAGENS / nome, dpi=150, bbox_inches="tight")
    return fig


# ------------------------------------------------------------------------
def curva_estrategia(dev_validacao: pd.DataFrame, corte_v1: int):
    """Taxa de aprovação x taxa de maus de cada score (amostra de validação)."""
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for versao in ("v1", "v2"):
        s = dev_validacao[f"score_{versao}"].to_numpy()
        mau = dev_validacao["mau"].to_numpy()
        cortes = np.arange(np.percentile(s, 5), np.percentile(s, 95))
        aprov = [(s >= c).mean() for c in cortes]
        taxa = [mau[s >= c].mean() for c in cortes]
        ax.plot(aprov, taxa, color=COR[versao], label=NOME[versao])
    s1 = dev_validacao["score_v1"].to_numpy()
    a1, t1 = (s1 >= corte_v1).mean(), dev_validacao["mau"].to_numpy()[s1 >= corte_v1].mean()
    ax.scatter([a1], [t1], s=64, color=COR["v1"], edgecolor="white", linewidth=2, zorder=5)
    ax.annotate(f"Política atual (corte {corte_v1})", (a1, t1), xytext=(-12, 14),
                textcoords="offset points", ha="right", color=TEXTO_2, fontsize=9)
    _pct(ax, "x"); _pct(ax, "y")
    ax.set_xlabel("Taxa de aprovação"); ax.set_ylabel("Taxa de maus entre aprovados")
    ax.set_title("Curva de estratégia: com a mesma aprovação, o v2 aprova menos maus")
    ax.legend(loc="upper left")
    _rodape(fig, "Amostra de validação do desenvolvimento (30%). Dados fictícios.")
    return _salvar(fig, "01_curva_estrategia.png")


def aprovacao_mensal(tab: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 4))
    for braco, g in tab.groupby("grupo_teste"):
        ax.plot(g["mes_proposta"], g["taxa_aprovacao"], color=COR[braco], marker="o",
                markersize=5, label=NOME[braco])
    ax.set_ylim(0.45, 0.70); _pct(ax)
    ax.set_title("Taxa de aprovação por mês nos dois braços")
    ax.set_ylabel("Aprovação"); ax.tick_params(axis="x", rotation=45)
    ax.legend(loc="upper left", ncol=2)
    _rodape(fig, "O desafiante oscila mais porque recebe 1/4 do volume do campeão. Dados fictícios.")
    return _salvar(fig, "02_aprovacao_mensal.png")


def curva_safra(tab: pd.DataFrame, mob_maturacao: int):
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for braco, g in tab.groupby("grupo_teste"):
        ax.plot(g["mob"], g["ever90_acumulado"], color=COR[braco], marker="o", markersize=5, label=NOME[braco])
        fim = g[g["mob"] == mob_maturacao].iloc[0]
        ax.annotate(f"{100 * fim['ever90_acumulado']:.2f}%".replace(".", ","),
                    (fim["mob"], fim["ever90_acumulado"]),
                    xytext=(10, -14) if braco == C.BRACO_DESAFIANTE else (-10, 8),
                    ha="left" if braco == C.BRACO_DESAFIANTE else "right",
                    textcoords="offset points", color=TEXTO, fontsize=9, fontweight="bold")
    ax.axvline(mob_maturacao, color=TEXTO_2, linestyle="--", linewidth=1)
    ax.text(mob_maturacao + 0.15, ax.get_ylim()[1] * 0.96, "MOB 6 = métrica primária", color=TEXTO_2, fontsize=9)
    ax.set_xticks(range(1, 13)); _pct(ax, casas=1)
    ax.set_xlabel("Meses de vida do contrato (MOB)"); ax.set_ylabel("% acumulado com 90+ dias de atraso")
    ax.set_title("Curva de safra: o desafiante fica abaixo desde o MOB 3")
    ax.legend(loc="upper left")
    _rodape(fig, "Cada ponto usa só os contratos que já viveram aquele MOB na data-base. Dados fictícios.")
    return _salvar(fig, "03_curva_safra.png")


def inadimplencia_com_ic(res, n_campeao: int, n_desafiante: int):
    """Ever 90 MOB 6 por braço com intervalo de confiança de 95% de cada taxa."""
    fig, ax = plt.subplots(figsize=(7, 4))
    dados = [(C.BRACO_CAMPEAO, res.taxa_campeao, n_campeao), (C.BRACO_DESAFIANTE, res.taxa_desafiante, n_desafiante)]
    for i, (braco, p, n) in enumerate(dados):
        erro = 1.96 * np.sqrt(p * (1 - p) / n)
        ax.bar(i, p, width=0.5, color=COR[braco])
        ax.errorbar(i, p, yerr=erro, color=TEXTO, capsize=6, linewidth=1.2)
        ax.text(i, p + erro + 0.002, f"{100 * p:.2f}%".replace(".", ","), ha="center", fontweight="bold")
    ax.set_xticks([0, 1], [NOME[b] for b, *_ in dados]); _pct(ax, casas=0)
    ax.set_ylim(0, max(res.taxa_campeao, res.taxa_desafiante) * 1.35)
    ax.set_title("Ever 90 MOB 6 por braço (safras maduras)")
    dif = f"{res.diferenca_pp:+.2f}".replace(".", ",")
    lo, hi = (f"{v:+.2f}".replace(".", ",") for v in res.ic95_pp)
    p_valor = f"{res.p_valor:.4f}".replace(".", ",")
    ax.text(0.5, ax.get_ylim()[1] * 0.93, f"Diferença: {dif} p.p. (IC 95%: {lo} a {hi}) · p = {p_valor}",
            ha="center", color=TEXTO_2)
    ax.grid(axis="x", visible=False)
    _rodape(fig, "Barras de erro: IC 95% de cada taxa. Dados fictícios.")
    return _salvar(fig, "04_inadimplencia_por_braco.png")


def leitura_no_tempo(evol: pd.DataFrame):
    """Como a diferença de Ever 90 MOB 6 (e o IC) evoluiu a cada fechamento."""
    fig, ax = plt.subplots(figsize=(8, 4.4))
    x = np.arange(len(evol))
    ax.fill_between(x, evol["ic_inf"], evol["ic_sup"], color=COR[C.BRACO_DESAFIANTE], alpha=0.18, linewidth=0,
                    label="IC 95% da diferença")
    ax.plot(x, evol["diferenca_pp"], color=COR[C.BRACO_DESAFIANTE], marker="o", markersize=5,
            label="Diferença (desafiante − campeão)")
    ax.axhline(0, color=TEXTO_2, linewidth=1)
    for i, r in evol.iterrows():
        if r["amostra_ok"]:
            ax.annotate("amostra planejada\natingida", (i, r["ic_inf"]), xytext=(0, -30),
                        textcoords="offset points", ha="center", va="top", color=TEXTO_2, fontsize=8.5,
                        arrowprops=dict(arrowstyle="-", color=TEXTO_2, lw=0.8))
            break
    ax.set_xticks(x, evol["data_base"].str[:7], rotation=45)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:+.1f}".replace(".", ",")))
    ax.set_ylabel("Pontos percentuais"); ax.set_xlabel("Data-base do fechamento")
    ax.set_title("Leitura mês a mês: a estimativa oscila e o IC só estreita com mais safras maduras", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    _rodape(fig, "Ever 90 MOB 6, apenas safras maduras em cada data-base. Dados fictícios.")
    return _salvar(fig, "05_leitura_no_tempo.png")


def swap_set(tab: pd.DataFrame):
    t = tab.dropna(subset=["taxa_mau_observada"]).iloc[::-1]
    rotulos = {"1. Ambos aprovam": "Ambos aprovam", "2. Swap-out (só v1 aprova)": "Swap-out: só o v1 aprova",
               "3. Swap-in (só v2 aprova)": "Swap-in: só o v2 aprova"}
    fig, ax = plt.subplots(figsize=(8, 3.4))
    y = np.arange(len(t))
    ax.barh(y, t["taxa_mau_observada"], height=0.5, color="#257de0")
    for i, (v, n) in enumerate(zip(t["taxa_mau_observada"], t["contratos_maduros_observados"])):
        ax.text(v + 0.003, i, f"{100 * v:.1f}%".replace(".", ",") + f"  ({n:,} contratos)".replace(",", "."),
                va="center", color=TEXTO)
    ax.set_yticks(y, [rotulos[q] for q in t["quadrante"]]); _pct(ax, "x")
    ax.xaxis.set_major_locator(mtick.MultipleLocator(0.05))
    ax.set_xlim(0, t["taxa_mau_observada"].max() * 1.45); ax.grid(axis="y", visible=False)
    ax.set_title("Swap-set: o v2 troca clientes ruins por clientes melhores")
    ax.set_xlabel("Taxa de maus observada (Ever 90 MOB 6)")
    _rodape(fig, "Swap-out observado no campeão; swap-in observado no desafiante. Dados fictícios.")
    return _salvar(fig, "06_swap_set.png")


def margem_por_porte(por_porte: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(por_porte)); larg = 0.36
    for j, braco in enumerate([C.BRACO_CAMPEAO, C.BRACO_DESAFIANTE]):
        pos = x + (j - 0.5) * (larg + 0.02)
        ax.bar(pos, por_porte[braco], width=larg, color=COR[braco], label=NOME[braco])
        for xi, v in zip(pos, por_porte[braco]):
            ax.text(xi, v + 0.15, f"{v:.1f}%".replace(".", ","), ha="center", fontsize=9)
    ax.set_xticks(x, por_porte.index)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylim(0, por_porte.to_numpy().max() * 1.25); ax.grid(axis="x", visible=False)
    ax.set_ylabel("Resultado projetado / volume liberado")
    ax.set_title("Margem projetada por porte: o v2 rende mais em todos os portes")
    ax.legend(loc="upper left", ncol=2)
    _rodape(fig, "Premissas fictícias: funding 1,1% a.m., LGD 70%. Dados fictícios.")
    return _salvar(fig, "07_margem_por_porte.png")
