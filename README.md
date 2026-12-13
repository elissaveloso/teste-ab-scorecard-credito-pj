# Teste A/B de Scorecard — Crédito PJ (Champion x Challenger)

Um projeto completo de **teste de política de crédito**: um scorecard novo (v2), que soma dados transacionais de recebimentos (Pix/cartão) ao bureau, é testado contra o scorecard atual (v1) numa carteira de capital de giro para MEI, ME e EPP. Os dois braços aprovam o mesmo volume, e o projeto vai do desenho do experimento à decisão final, com SQL, Python e um relatório mensal de acompanhamento.

> ⚠️ **Todos os dados são fictícios**, gerados por simulação (`executar_pipeline.py`). Nenhuma empresa, cliente ou número real foi usado.

---

## Resultado em uma página

| | Campeão (v1) | Desafiante (v2) | Diferença |
|---|---|---|---|
| Divisão de empresas | 80,01% | 19,99% | SRM: p = 0,957 ✅ |
| Taxa de aprovação | 57,68% | 56,62% | −1,06 p.p. (guardrail ±2 p.p.) ✅ |
| **Ever 90 MOB 6** (métrica primária) | **5,91%** | **4,81%** | **−1,10 p.p.** · IC 95% [−1,78; −0,43] · p = 0,0025 ✅ |
| FPD30 (antecipada) | 3,56% | 3,09% | −0,47 p.p. |
| Margem projetada sobre o volume | 9,49% | 10,77% | +1,27 p.p. · IC 95% [+0,25; +2,19] ✅ |
| Ticket médio aprovado | R$ 88.182 | R$ 80.364 | −8,9% (guardrail ±10%) ⚠️ |

**Decisão: promover o v2**, com rollout gradual e grupo de controle de 5% no v1. O ticket fica sob monitoramento porque o v2 aprova um pouco menos de EPP.

O swap-set explica o ganho. Entre as empresas que **só o v1 aprovaria**, 14,8% viraram maus; entre as que **só o v2 aprovaria**, 8,3%. O v2 troca clientes ruins por clientes melhores sem mudar o volume.

<p align="center">
  <img src="imagens/03_curva_safra.png" width="49%">
  <img src="imagens/06_swap_set.png" width="49%">
</p>
<p align="center">
  <img src="imagens/04_inadimplencia_por_braco.png" width="49%">
  <img src="imagens/05_leitura_no_tempo.png" width="49%">
</p>

---

## O que este projeto mostra

| Tema | Onde está |
|---|---|
| **Desenho de experimento**: hipótese, MDE, tamanho de amostra com divisão 80/20, regra de decisão registrada antes | [`docs/plano_do_experimento.md`](docs/plano_do_experimento.md) |
| **Scorecard clássico**: faixas → WoE → regressão logística → pontos (escala PDO), IV, Gini, KS, PSI | [`src/scorecard.py`](src/scorecard.py) |
| **Mecânica do teste**: sorteio por hash da empresa, modo sombra, calibração do corte e das faixas de preço | [`src/experimento.py`](src/experimento.py) |
| **SQL analítico**: CTEs, funções de janela, CTE recursiva, leitura "como estava" em qualquer data-base | [`sql/analises/`](sql/analises) |
| **Estatística**: SRM (qui-quadrado), SMD, teste z de proporções, IC, bootstrap, risco de *peeking* | [`src/analise.py`](src/analise.py) |
| **Visão de negócio**: swap-set, curva de safra, margem por porte, guardrails de mix e ticket | [notebook](notebooks/analise_teste_ab.ipynb) |
| **Rotina de monitoramento**: relatório mensal automático com alertas | [`src/relatorio_mensal.py`](src/relatorio_mensal.py) · [`relatorios/`](relatorios) |
| **Qualidade**: testes que conferem SQL contra pandas | [`tests/`](tests) |

---

## A história do teste

1. **Desenvolvimento.** Com uma amostra histórica de 40 mil empresas, foram construídos dois scorecards. Na validação, o v1 tem Gini 0,511 e o v2 tem Gini 0,588.
2. **Calibração (ago/2025, modo sombra).** O corte do v2 foi definido para aprovar a mesma proporção que o v1 (515 contra 510). As faixas de preço do v2 foram ajustadas para manter o mesmo mix de faixas. Assim, o teste mede **só o efeito do score**, e não "score + desconto de juros".
3. **Teste no ar (set/2025 a ago/2026).** 70.557 propostas de 67.198 empresas. Cada empresa é sorteada uma vez (80/20) pelo hash do id, e quem pede de novo cai sempre no mesmo braço.
4. **Acompanhamento mensal.** Os fechamentos de fev/2026 e jun/2026 ([relatórios](relatorios)) mostram o veredito **AGUARDAR**: ainda não há amostra madura, e os indicadores antecipados e os guardrails são monitorados.
5. **Leitura final (data-base 30/11/2026).** Nove safras completaram MOB 6, com 20.446 contratos maduros no campeão e 5.014 no desafiante (o plano pedia 18.952 e 4.738). Todos os critérios foram atendidos.

### Por que não decidir antes

![Leitura mês a mês](imagens/05_leitura_no_tempo.png)

A diferença oscilou entre −0,6 e −1,3 p.p. nas primeiras leituras. Em alguns meses o p-valor já ficava abaixo de 5%, mas parar na primeira vez que isso acontece (*peeking*) aumenta o risco de falso positivo. A data de leitura foi fixada no plano.

---

## Estrutura

```
teste-ab-scorecard-credito-pj/
├── config.py                    # todos os parâmetros (datas, cortes, guardrails, premissas)
├── executar_pipeline.py         # monta o banco do zero (~10 s)
├── src/
│   ├── gerar_dados.py           # empresas PJ fictícias e risco "verdadeiro"
│   ├── scorecard.py             # WoE, regressão logística, pontos, Gini, KS, PSI
│   ├── experimento.py           # sorteio, calibração, decisão de crédito
│   ├── desempenho.py            # fechamento mensal de cada contrato (atraso e saldo)
│   ├── banco.py                 # conexão e leitura das consultas SQL
│   ├── analise.py               # testes estatísticos, financeiro e regra de decisão
│   ├── graficos.py              # gráficos do README e do notebook
│   └── relatorio_mensal.py      # relatório de acompanhamento com alertas
├── sql/
│   ├── 00_schema.sql            # estrutura do banco
│   └── analises/                # 11 consultas, todas com o parâmetro :data_base
├── notebooks/analise_teste_ab.ipynb
├── relatorios/                  # relatórios de fev/26, jun/26 e nov/26
├── docs/                        # plano do experimento e dicionário de dados
├── imagens/
└── tests/
```

### Consultas SQL

| Arquivo | Pergunta |
|---|---|
| `01_divisao_srm.sql` | A divisão 80/20 se manteve? |
| `02_integridade.sql` | Alguma empresa caiu nos dois braços? Algum braço decidiu com o score errado? |
| `03_aprovacao_por_braco.sql` | Funil: aprovação, motivos, conversão, ticket e taxa |
| `04_aprovacao_por_mes.sql` | A aprovação ficou estável mês a mês? |
| `05_maturidade_safras.sql` | Quais safras já podem entrar na métrica primária? |
| `06_inadimplencia_por_braco.sql` | Ever 90 MOB 6, Ever 30 MOB 3 e FPD30 por braço |
| `07_inadimplencia_por_safra.sql` | As mesmas métricas por safra |
| `08_curva_safra.sql` | Curva de safra (vintage) com CTE recursiva |
| `09_swap_set.sql` | Quem só o v1 aprovaria x quem só o v2 aprovaria |
| `10_guardrails_mix.sql` | O mix de porte dos aprovados mudou? |
| `11_base_resultado_financeiro.sql` | Exposição no default de cada contrato maduro |

Todas aceitam `:data_base`. Se ficar vazio, usam a data-base do experimento. Com uma data passada, mostram o teste "como estava" naquele fechamento.

---

## Como rodar

Testado com Python 3.13, pandas 3.0 e statsmodels 0.15.

```bash
git clone https://github.com/elissaveloso/teste-ab-scorecard-credito-pj.git
cd teste-ab-scorecard-credito-pj

python -m venv .venv
# Windows:      .venv\Scripts\activate
# Mac / Linux:  source .venv/bin/activate
pip install -r requirements.txt

python executar_pipeline.py                              # 1. monta dados/credito_ab.db
python -m src.relatorio_mensal                           # 2. relatório da data-base final
python -m src.relatorio_mensal --data-base 2026-06-30    #    ou de um fechamento anterior
jupyter notebook notebooks/analise_teste_ab.ipynb        # 3. análise completa
python -m pytest -q                                      # 4. testes
```

O banco (`dados/credito_ab.db`, ~60 MB) não vai para o Git: ele é recriado de forma idêntica pelo pipeline (semente fixa). Para abrir as consultas num editor visual, use o [DB Browser for SQLite](https://sqlitebrowser.org/).

---

## Escolhas de método

- **Sorteio por empresa, e não por proposta**: evita que a mesma empresa seja avaliada pelos dois scores em pedidos diferentes.
- **Modo sombra**: os dois scores são calculados para todas as propostas. É isso que permite o swap-set e a comparação de Gini dentro de cada braço.
- **Mesma aprovação nos dois braços**: deixa a pergunta limpa ("o v2 escolhe melhor?"). O próximo teste pode usar a outra ponta da curva: mais aprovação com a mesma inadimplência.
- **Métrica financeira sobre o volume, e não por proposta**: o resultado por proposta é dominado por poucos contratos grandes de EPP e fica muito ruidoso (IC de −R$ 640 a +R$ 343). Ele aparece no relatório só como leitura descritiva.

## Limitações

- O desempenho histórico existe para todas as empresas da amostra de desenvolvimento. Na vida real, seria preciso fazer **inferência de rejeitados**.
- O resultado financeiro usa premissas simples: sem cura após 90 dias, sem recuperação e sem valor presente.
- A conversão pós-aprovação é uma premissa fixa por faixa.

## Referências

- Kohavi, R.; Tang, D.; Xu, Y. *Trustworthy Online Controlled Experiments: A Practical Guide to A/B Testing*. Cambridge University Press, 2020. [cambridge.org](https://www.cambridge.org/core/books/trustworthy-online-controlled-experiments/D97B26382EB0EB2DC2019A7A7B518F59)
- Fabijan, A. et al. *Diagnosing Sample Ratio Mismatch in Online Controlled Experiments: A Taxonomy and Rules of Thumb for Practitioners*. KDD, 2019. [Microsoft Research](https://www.microsoft.com/en-us/research/?p=651990)
- Siddiqi, N. *Credit Risk Scorecards: Developing and Implementing Intelligent Credit Scoring*. Wiley, 2006 (2ª edição: *Intelligent Credit Scoring*, 2017). [SAS](https://support.sas.com/en/books/reference-books/intelligent-credit-scoring.html)
- Potgieter, C. J. et al. *The Population Resemblance Statistic: A Chi-Square Measure of Fit for Banking*. arXiv, 2023 (discute a origem dos limites 0,10 e 0,25 do PSI). [arxiv.org](https://arxiv.org/abs/2307.11878)
- Ruddick, L. *The Benefits of Champion/Challenger Testing in Decision Management*. FICO Blog, 19/12/2025. [fico.com](https://www.fico.com/blogs/benefits-championchallenger-testing-decision-management)

---

**Autora:** Elissa Dias Veloso, Analista de Crédito (crédito PJ, risco e analytics).
<!-- Coloque aqui o link do seu LinkedIn -->
