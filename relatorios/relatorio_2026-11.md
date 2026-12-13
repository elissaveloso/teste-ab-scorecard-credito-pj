# Relatório mensal — Teste A/B de scorecard (AB-SCORE-PJ-01)

**Data-base:** 2026-11-30 · **Gerado em:** 2026-12-12 · **Desenho:** 80% campeão (score v1, corte 510) x 20% desafiante (score v2, corte 515)

> Dados 100% fictícios, gerados por simulação para estudo.

## Veredito

**PROMOVER O DESAFIANTE (v2) a campeão, com rollout gradual.**

| Status | Critério do plano |
|---|---|
| ✅ | Sem SRM (p >= 0,001) |
| ✅ | Integridade sem problemas |
| ✅ | Braços balanceados (SMD abaixo de 0,10) |
| ✅ | Amostra madura suficiente |
| ✅ | Ever90 MOB6 menor e significativo |
| ✅ | Guardrail aprovação (±2 p.p.) |
| ✅ | Guardrail ticket (±10%) |
| ✅ | Guardrail mix de porte (±5 p.p.) |
| ✅ | Margem sobre volume não pior |

## Alertas de monitoramento

- **ATENÇÃO:** Ticket médio do desafiante -8,9% versus o campeão — perto do limite de ±10%.

## 1. Integridade do experimento

- Divisão de empresas: campeão 53.764 (80,01%) x desafiante 13.434 (19,99%). Teste de SRM: qui² = 0,003, p = 0,957.
- Maior diferença padronizada entre os braços: 0,024 (limite 0,10).
- Checagens da consulta 02: 0 problema(s).

## 2. Funil e guardrails

| Braço | Propostas | Aprovação | Conversão | Ticket médio aprovado | Taxa média a.m. |
|---|---|---|---|---|---|
| CAMPEAO | 56.437 | 57,68% | 88,70% | R$ 88.182 | 2,85% |
| DESAFIANTE | 14.120 | 56,62% | 88,72% | R$ 80.364 | 2,85% |

Diferença de aprovação: -1,06 p.p. (IC 95%: -1,97 p.p. a -0,14 p.p.). Ticket: -8,9%.

| Porte | % dos aprovados (campeão) | % dos aprovados (desafiante) | Diferença |
|---|---|---|---|
| EPP | 25,00% | 22,91% | -2,09 p.p. |
| ME | 43,15% | 43,43% | +0,27 p.p. |
| MEI | 31,84% | 33,66% | +1,82 p.p. |

## 3. Inadimplência

Amostra madura necessária (plano): 18.952 contratos no campeão e 4.738 no desafiante. Disponível: 20.446 e 5.014.

| Métrica | Contratos campeão | Taxa campeão | Contratos desafiante | Taxa desafiante | Diferença | IC 95% | p-valor |
|---|---|---|---|---|---|---|---|
| 1. Ever90 MOB6 (primária) | 20.446 | 5,91% | 5.014 | 4,81% | -1,10 p.p. | -1,78 p.p. a -0,43 p.p. | 0,0025 |
| 2. Ever30 MOB3 (antecipada) | 28.422 | 8,87% | 7.001 | 7,99% | -0,89 p.p. | -1,60 p.p. a -0,17 p.p. | 0,0181 |
| 3. FPD30 (antecipada) | 28.875 | 3,56% | 7.093 | 3,09% | -0,47 p.p. | -0,93 p.p. a -0,02 p.p. | 0,0512 |

## 4. Maturidade das safras

9 de 13 safras maduras para Ever 90 MOB 6.

| Safra | Contratos campeão | Contratos desafiante | MOB na data-base | Status |
|---|---|---|---|---|
| 2025-09 | 2.090 | 548 | 14 | MADURA |
| 2025-10 | 2.175 | 531 | 13 | MADURA |
| 2025-11 | 2.122 | 465 | 12 | MADURA |
| 2025-12 | 2.080 | 526 | 11 | MADURA |
| 2026-01 | 2.145 | 544 | 10 | MADURA |
| 2026-02 | 2.262 | 590 | 9 | MADURA |
| 2026-03 | 2.402 | 566 | 8 | MADURA |
| 2026-04 | 2.546 | 608 | 7 | MADURA |
| 2026-05 | 2.624 | 636 | 6 | MADURA |
| 2026-06 | 2.764 | 664 | 5 | IMATURA (só leitura antecipada) |
| 2026-07 | 2.634 | 649 | 4 | IMATURA (só leitura antecipada) |
| 2026-08 | 2.578 | 674 | 3 | IMATURA (só leitura antecipada) |
| 2026-09 | 453 | 92 | 2 | IMATURA (só leitura antecipada) |

## 5. Swap-set (quem cada score aprovaria)

| Quadrante | Propostas elegíveis | % elegíveis | Contratos maduros observados | Taxa de maus observada | Observado em |
|---|---|---|---|---|---|
| 1. Ambos aprovam | 34.373 | 50,16% | 21.660 | 4,31% | CAMPEAO,DESAFIANTE |
| 2. Swap-out (só v1 aprova) | 6.250 | 9,12% | 3.067 | 14,84% | CAMPEAO |
| 3. Swap-in (só v2 aprova) | 5.661 | 8,26% | 733 | 8,32% | DESAFIANTE |
| 4. Ambos reprovam | 22.248 | 32,46% | 0 | — | — |

## 6. Resultado financeiro projetado (premissas fictícias)

| Braço | Contratos | Juros | Funding | Perda | Margem (resultado/volume) |
|---|---|---|---|---|---|
| CAMPEAO | 20.446 | 23,11% | 10,01% | 3,61% | 9,49% |
| DESAFIANTE | 5.014 | 23,98% | 10,19% | 3,02% | 10,77% |

Diferença de margem (desafiante - campeão): **+1,27 p.p.** (IC 95% bootstrap: +0,25 p.p. a +2,19 p.p.).

Leitura descritiva — resultado por proposta recebida (propostas até 2026-04): campeão R$ 4.488, desafiante R$ 4.337 (diferença R$ -152, IC 95%: R$ -640 a R$ 343). Essa leitura é muito influenciada pelo mix de porte (poucos contratos grandes de EPP), por isso não é critério de decisão.

## 7. Próximos passos

1. Levar o resultado ao comitê de crédito com este relatório e o notebook de análise.
2. Rollout gradual do v2: 50% das empresas por 2 meses, depois 100%, mantendo um grupo de controle de 5% no v1 para monitorar a degradação do modelo.
3. Acompanhar mensalmente: PSI do v2, FPD30, mix de porte (EPP) e ticket médio.
4. Abrir o próximo desafiante (ex.: corte do v2 mais baixo, para crescer aprovação com a mesma inadimplência do v1).
