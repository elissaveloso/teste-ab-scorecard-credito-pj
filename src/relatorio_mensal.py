"""
Relatório mensal de acompanhamento do teste A/B.

Roda todas as checagens do plano para uma data-base e grava um markdown em
relatorios/relatorio_AAAA-MM.md. É o que se rodaria todo mês depois do
fechamento da carteira.

Uso:
    python -m src.relatorio_mensal                       # data-base do experimento
    python -m src.relatorio_mensal --data-base 2026-06-30
"""
import argparse
from datetime import date

import pandas as pd

import config as C
from src import analise as A
from src import banco


# ----------------------------------------------------------------- formatação pt-BR
def pct(x: float, casas: int = 2) -> str:
    return f"{100 * x:.{casas}f}%".replace(".", ",")


def pp(x: float, casas: int = 2) -> str:
    return f"{x:+.{casas}f}".replace(".", ",") + " p.p."


def dec(x: float, casas: int = 3) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def num(x: float, casas: int = 0) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais(x: float) -> str:
    return "R$ " + num(x, 0)


def tabela_md(df: pd.DataFrame) -> str:
    cab = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join(["---"] * len(df.columns)) + "|"
    linhas = ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join([cab, sep, *linhas])


# ----------------------------------------------------------------- alertas
def alertas(con, r: dict, data_base: str | None) -> list[tuple[str, str]]:
    """Regras de monitoramento: (nível, mensagem)."""
    saida = []
    if r["srm"]["alarme"]:
        saida.append(("CRÍTICO", f"SRM detectado (p = {dec(r['srm']['p_valor'], 4)}). Pausar a leitura e auditar a esteira."))
    if int(r["integridade"]["qtd_problemas"].sum()) > 0:
        saida.append(("CRÍTICO", "Há falhas de integridade (consulta 02). Corrigir antes de ler resultados."))

    psi = A.psi_scores(con, data_base).tail(1).iloc[0]
    for versao in ("v1", "v2"):
        v = psi[f"psi_{versao}"]
        if v > C.LIMIAR_PSI_CRITICO:
            saida.append(("CRÍTICO", f"PSI do score {versao} em {psi['mes_proposta']} = {dec(v)}: população mudou muito."))
        elif v > C.LIMIAR_PSI_ATENCAO:
            saida.append(("ATENÇÃO", f"PSI do score {versao} em {psi['mes_proposta']} = {dec(v)}: acompanhar."))

    # FPD30 das 2 últimas safras com leitura: desafiante pior por mais de 1 p.p. = parar
    safra = banco.consultar(con, "07_inadimplencia_por_safra.sql", data_base)
    fpd = safra.pivot(index="safra", columns="grupo_teste", values="fpd30").dropna().tail(2)
    if len(fpd) == 2 and ((fpd[C.BRACO_DESAFIANTE] - fpd[C.BRACO_CAMPEAO]) > 0.01).all():
        saida.append(("CRÍTICO", "FPD30 do desafiante mais de 1 p.p. acima do campeão nas 2 últimas safras. "
                                 "Avaliar parada antecipada do teste (regra de segurança)."))

    if abs(r["aprovacao"].diferenca_pp) > C.GUARDRAIL_APROVACAO_PP:
        saida.append(("ATENÇÃO", f"Aprovação do desafiante fora do guardrail ({pp(r['aprovacao'].diferenca_pp)})."))
    if abs(r["ticket_dif_pct"]) > 0.8 * C.GUARDRAIL_TICKET_PCT:
        saida.append(("ATENÇÃO", f"Ticket médio do desafiante {num(r['ticket_dif_pct'], 1)}% versus o campeão — "
                                 f"perto do limite de ±{num(C.GUARDRAIL_TICKET_PCT)}%."))
    if not saida:
        saida.append(("OK", "Nenhum alerta neste fechamento."))
    return saida


# ----------------------------------------------------------------- relatório
def gerar(data_base: str | None = None) -> str:
    con = banco.conectar()
    exp = pd.read_sql_query("SELECT * FROM experimento", con).iloc[0]
    data_base = data_base or exp["data_base"]
    r = A.avaliar_teste(con, data_base)
    p = r["plano"]
    md = []

    md.append(f"# Relatório mensal — Teste A/B de scorecard ({exp['id_experimento']})\n")
    md.append(f"**Data-base:** {data_base} · **Gerado em:** {date.today():%Y-%m-%d} · "
              f"**Desenho:** {100 - exp['pct_desafiante']}% campeão (score v1, corte {exp['corte_v1']}) x "
              f"{exp['pct_desafiante']}% desafiante (score v2, corte {exp['corte_v2']})\n")
    md.append("> Dados 100% fictícios, gerados por simulação para estudo.\n")

    md.append("## Veredito\n")
    md.append(f"**{r['veredito']}**\n")
    checks = pd.DataFrame([("✅" if ok else "❌", nome) for nome, ok in r["checks"].items()],
                          columns=["Status", "Critério do plano"])
    md.append(tabela_md(checks) + "\n")

    md.append("## Alertas de monitoramento\n")
    for nivel, msg in alertas(con, r, data_base):
        md.append(f"- **{nivel}:** {msg}")
    md.append("")

    # 1. integridade
    d = r["divisao"]
    md.append("## 1. Integridade do experimento\n")
    md.append(f"- Divisão de empresas: campeão {num(d.loc['CAMPEAO', 'empresas'])} "
              f"({num(d.loc['CAMPEAO', 'pct_empresas_observado'], 2)}%) x desafiante "
              f"{num(d.loc['DESAFIANTE', 'empresas'])} ({num(d.loc['DESAFIANTE', 'pct_empresas_observado'], 2)}%). "
              f"Teste de SRM: qui² = {dec(r['srm']['qui2'])}, p = {dec(r['srm']['p_valor'])}.")
    md.append(f"- Maior diferença padronizada entre os braços: {dec(r['balanceamento']['smd'].abs().max())} "
              f"(limite {dec(C.LIMIAR_SMD, 2)}).")
    md.append(f"- Checagens da consulta 02: {int(r['integridade']['qtd_problemas'].sum())} problema(s).\n")

    # 2. funil
    f = r["funil"]
    md.append("## 2. Funil e guardrails\n")
    funil = pd.DataFrame({
        "Braço": f.index,
        "Propostas": [num(v) for v in f["propostas"]],
        "Aprovação": [pct(v) for v in f["taxa_aprovacao"]],
        "Conversão": [pct(v) for v in f["taxa_conversao"]],
        "Ticket médio aprovado": [reais(v) for v in f["ticket_medio_aprovado"]],
        "Taxa média a.m.": [pct(v) for v in f["taxa_media_am"]],
    })
    md.append(tabela_md(funil) + "\n")
    a = r["aprovacao"]
    md.append(f"Diferença de aprovação: {pp(a.diferenca_pp)} (IC 95%: {pp(a.ic95_pp[0])} a {pp(a.ic95_pp[1])}). "
              f"Ticket: {num(r['ticket_dif_pct'], 1)}%.\n")
    mix = r["mix"].assign(pct_campeao=lambda t: t["pct_campeao"].map(lambda v: num(v, 2) + "%"),
                          pct_desafiante=lambda t: t["pct_desafiante"].map(lambda v: num(v, 2) + "%"),
                          diferenca_pp=lambda t: t["diferenca_pp"].map(pp))
    mix.columns = ["Porte", "% dos aprovados (campeão)", "% dos aprovados (desafiante)", "Diferença"]
    md.append(tabela_md(mix) + "\n")

    # 3. inadimplência
    md.append("## 3. Inadimplência\n")
    md.append(f"Amostra madura necessária (plano): {num(p['n_campeao'])} contratos no campeão e "
              f"{num(p['n_desafiante'])} no desafiante. Disponível: {num(r['n_maduro'][0])} e {num(r['n_maduro'][1])}.\n")
    inad = r["inadimplencia"].pivot(index="metrica", columns="grupo_teste", values=["contratos", "taxa"])
    linhas = []
    for metrica in inad.index:
        try:
            comp = A.comparar_metrica(r["inadimplencia"], metrica)
            ic = f"{pp(comp.ic95_pp[0])} a {pp(comp.ic95_pp[1])}"
            dif, pv = pp(comp.diferenca_pp), dec(comp.p_valor, 4)
        except KeyError:
            ic = dif = pv = "—"
        linhas.append((metrica, num(inad.loc[metrica, ("contratos", "CAMPEAO")]),
                       pct(inad.loc[metrica, ("taxa", "CAMPEAO")]),
                       num(inad.loc[metrica, ("contratos", "DESAFIANTE")]),
                       pct(inad.loc[metrica, ("taxa", "DESAFIANTE")]), dif, ic, pv))
    md.append(tabela_md(pd.DataFrame(linhas, columns=[
        "Métrica", "Contratos campeão", "Taxa campeão", "Contratos desafiante", "Taxa desafiante",
        "Diferença", "IC 95%", "p-valor"])) + "\n")
    if r["mau"] is None:
        md.append("Nenhuma safra completou 6 meses: a métrica primária ainda não pode ser lida.\n")

    # 4. maturidade
    mat = banco.consultar(con, "05_maturidade_safras.sql", data_base)
    md.append("## 4. Maturidade das safras\n")
    md.append(f"{(mat['status'] == 'MADURA').sum()} de {len(mat)} safras maduras para Ever 90 MOB 6.\n")
    for col in ("contratos_campeao", "contratos_desafiante"):
        mat[col] = mat[col].map(num)
    md.append(tabela_md(mat.rename(columns={"safra": "Safra", "contratos_campeao": "Contratos campeão",
                                            "contratos_desafiante": "Contratos desafiante",
                                            "mob_na_data_base": "MOB na data-base", "status": "Status"})) + "\n")

    # 5. swap-set
    sw = banco.consultar(con, "09_swap_set.sql", data_base)
    md.append("## 5. Swap-set (quem cada score aprovaria)\n")
    sw_fmt = pd.DataFrame({
        "Quadrante": sw["quadrante"], "Propostas elegíveis": sw["propostas_elegiveis"].map(num),
        "% elegíveis": sw["pct_elegiveis"].map(lambda v: num(v, 2) + "%"),
        "Contratos maduros observados": sw["contratos_maduros_observados"].map(num),
        "Taxa de maus observada": sw["taxa_mau_observada"].map(lambda v: "—" if pd.isna(v) else pct(v)),
        "Observado em": sw["observado_em"].fillna("—"),
    })
    md.append(tabela_md(sw_fmt) + "\n")

    # 6. financeiro
    md.append("## 6. Resultado financeiro projetado (premissas fictícias)\n")
    fin = r["financeiro"]
    if fin is None:
        md.append("Sem contratos maduros ainda.\n")
    else:
        m = fin["margem"]
        md.append(tabela_md(pd.DataFrame({
            "Braço": m.index, "Contratos": m["contratos"].map(num),
            "Juros": m["juros"].map(lambda v: num(v, 2) + "%"),
            "Funding": m["funding"].map(lambda v: num(v, 2) + "%"),
            "Perda": m["perda"].map(lambda v: num(v, 2) + "%"),
            "Margem (resultado/volume)": m["resultado"].map(lambda v: num(v, 2) + "%"),
        })) + "\n")
        lo, hi = fin["ic95_margem_pp"]
        md.append(f"Diferença de margem (desafiante - campeão): **{pp(fin['dif_margem_pp'])}** "
                  f"(IC 95% bootstrap: {pp(lo)} a {pp(hi)}).\n")
        rp = fin["resultado_por_proposta"]
        lo, hi = fin["ic95_por_proposta"]
        md.append(f"Leitura descritiva — resultado por proposta recebida (propostas até {fin['ultimo_mes_proposta']}): "
                  f"campeão {reais(rp.loc['CAMPEAO', 'resultado_medio'])}, desafiante "
                  f"{reais(rp.loc['DESAFIANTE', 'resultado_medio'])} (diferença {reais(fin['dif_por_proposta'])}, "
                  f"IC 95%: {reais(lo)} a {reais(hi)}). Essa leitura é muito influenciada pelo mix de porte "
                  f"(poucos contratos grandes de EPP), por isso não é critério de decisão.\n")

    # 7. próximos passos
    md.append("## 7. Próximos passos\n")
    if r["veredito"].startswith("PROMOVER"):
        md += ["1. Levar o resultado ao comitê de crédito com este relatório e o notebook de análise.",
               "2. Rollout gradual do v2: 50% das empresas por 2 meses, depois 100%, mantendo um grupo de "
               "controle de 5% no v1 para monitorar a degradação do modelo.",
               "3. Acompanhar mensalmente: PSI do v2, FPD30, mix de porte (EPP) e ticket médio.",
               "4. Abrir o próximo desafiante (ex.: corte do v2 mais baixo, para crescer aprovação com a mesma inadimplência do v1)."]
    elif r["veredito"].startswith("AGUARDAR"):
        md += ["1. Não encerrar o teste antes da hora: olhar os números antes de a amostra madura existir aumenta o "
               "risco de falso positivo.",
               "2. Seguir com os indicadores antecipados (FPD30, Ever 30 MOB 3) e os guardrails neste relatório.",
               "3. Rodar novamente no próximo fechamento mensal."]
    else:
        md += ["1. Documentar o aprendizado e manter o v1.", "2. Revisar o desafiante antes de um novo teste."]
    md.append("")

    texto = "\n".join(md)
    C.PASTA_RELATORIOS.mkdir(exist_ok=True)
    destino = C.PASTA_RELATORIOS / f"relatorio_{data_base[:7]}.md"
    destino.write_text(texto, encoding="utf-8")
    con.close()
    print(f"Relatório salvo em {destino.relative_to(C.RAIZ)}")
    return texto


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-base", help="AAAA-MM-DD (último dia do mês). Vazio = data-base do experimento.")
    gerar(parser.parse_args().data_base)
