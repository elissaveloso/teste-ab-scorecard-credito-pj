# Relatório mensal — Teste A/B de scorecard (AB-SCORE-PJ-01)

**Data-base:** 2026-06-30 · **Gerado em:** 2026-12-12 · **Desenho:** 80% campeão (score v1, corte 510) x 20% desafiante (score v2, corte 515)

> Dados 100% fictícios, gerados por simulação para estudo.

## Veredito

**AGUARDAR MATURAÇÃO: ainda não há contratos maduros suficientes. Acompanhe os indicadores antecipados (FPD30) e os guardrails.**

| Status | Critério do plano |
|---|---|
| ✅ | Sem SRM (p >= 0,001) |
| ✅ | Integridade sem problemas |
| ✅ | Braços balanceados (SMD abaixo de 0,10) |
| ❌ | Amostra madura suficiente |
| ❌ | Ever90 MOB6 menor e significativo |
| ✅ | Guardrail aprovação (±2 p.p.) |
| ✅ | Guardrail ticket (±10%) |
| ✅ | Guardrail mix de porte (±5 p.p.) |
| ✅ | Margem sobre volume não pior |

## Alertas de monitoramento

- **ATENÇÃO:** Ticket médio do desafiante -9,1% versus o campeão — perto do limite de ±10%.

## 1. Integridade do experimento

- Divisão de empresas: campeão 44.092 (80,05%) x desafiante 10.989 (19,95%). Teste de SRM: qui² = 0,084, p = 0,772.
- Maior diferença padronizada entre os braços: 0,026 (limite 0,10).
- Checagens da consulta 02: 0 problema(s).

## 2. Funil e guardrails

| Braço | Propostas | Aprovação | Conversão | Ticket médio aprovado | Taxa média a.m. |
|---|---|---|---|---|---|
| CAMPEAO | 45.658 | 57,82% | 88,67% | R$ 89.022 | 2,85% |
| DESAFIANTE | 11.415 | 56,67% | 88,61% | R$ 80.913 | 2,86% |

Diferença de aprovação: -1,15 p.p. (IC 95%: -2,16 p.p. a -0,13 p.p.). Ticket: -9,1%.

| Porte | % dos aprovados (campeão) | % dos aprovados (desafiante) | Diferença |
|---|---|---|---|
| EPP | 25,16% | 23,30% | -1,87 p.p. |
| ME | 43,15% | 43,07% | -0,09 p.p. |
| MEI | 31,68% | 33,64% | +1,95 p.p. |

## 3. Inadimplência

Amostra madura necessária (plano): 18.952 contratos no campeão e 4.738 no desafiante. Disponível: 8.467 e 2.070.

| Métrica | Contratos campeão | Taxa campeão | Contratos desafiante | Taxa desafiante | Diferença | IC 95% | p-valor |
|---|---|---|---|---|---|---|---|
| 1. Ever90 MOB6 (primária) | 8.467 | 5,76% | 2.070 | 4,78% | -0,98 p.p. | -2,03 p.p. a +0,06 p.p. | 0,0811 |
| 2. Ever30 MOB3 (antecipada) | 15.276 | 8,68% | 3.770 | 8,46% | -0,22 p.p. | -1,21 p.p. a +0,78 p.p. | 0,6685 |
| 3. FPD30 (antecipada) | 20.446 | 3,60% | 5.014 | 3,03% | -0,57 p.p. | -1,11 p.p. a -0,03 p.p. | 0,0494 |

## 4. Maturidade das safras

4 de 10 safras maduras para Ever 90 MOB 6.

| Safra | Contratos campeão | Contratos desafiante | MOB na data-base | Status |
|---|---|---|---|---|
| 2025-09 | 2.090 | 548 | 9 | MADURA |
| 2025-10 | 2.175 | 531 | 8 | MADURA |
| 2025-11 | 2.122 | 465 | 7 | MADURA |
| 2025-12 | 2.080 | 526 | 6 | MADURA |
| 2026-01 | 2.145 | 544 | 5 | IMATURA (só leitura antecipada) |
| 2026-02 | 2.262 | 590 | 4 | IMATURA (só leitura antecipada) |
| 2026-03 | 2.402 | 566 | 3 | IMATURA (só leitura antecipada) |
| 2026-04 | 2.546 | 608 | 2 | IMATURA (só leitura antecipada) |
| 2026-05 | 2.624 | 636 | 1 | IMATURA (só leitura antecipada) |
| 2026-06 | 2.764 | 664 | 0 | IMATURA (só leitura antecipada) |

## 5. Swap-set (quem cada score aprovaria)

| Quadrante | Propostas elegíveis | % elegíveis | Contratos maduros observados | Taxa de maus observada | Observado em |
|---|---|---|---|---|---|
| 1. Ambos aprovam | 27.859 | 50,25% | 8.919 | 4,12% | CAMPEAO,DESAFIANTE |
| 2. Swap-out (só v1 aprova) | 5.052 | 9,11% | 1.302 | 14,90% | CAMPEAO |
| 3. Swap-in (só v2 aprova) | 4.574 | 8,25% | 316 | 8,23% | DESAFIANTE |
| 4. Ambos reprovam | 17.954 | 32,39% | 0 | — | — |

## 6. Resultado financeiro projetado (premissas fictícias)

| Braço | Contratos | Juros | Funding | Perda | Margem (resultado/volume) |
|---|---|---|---|---|---|
| CAMPEAO | 8.467 | 23,16% | 10,00% | 3,09% | 10,07% |
| DESAFIANTE | 2.070 | 24,17% | 10,35% | 2,74% | 11,08% |

Diferença de margem (desafiante - campeão): **+1,01 p.p.** (IC 95% bootstrap: -0,50 p.p. a +2,40 p.p.).

Leitura descritiva — resultado por proposta recebida (propostas até 2025-11): campeão R$ 4.660, desafiante R$ 4.372 (diferença R$ -288, IC 95%: R$ -1.121 a R$ 565). Essa leitura é muito influenciada pelo mix de porte (poucos contratos grandes de EPP), por isso não é critério de decisão.

## 7. Próximos passos

1. Não encerrar o teste antes da hora: olhar os números antes de a amostra madura existir aumenta o risco de falso positivo.
2. Seguir com os indicadores antecipados (FPD30, Ever 30 MOB 3) e os guardrails neste relatório.
3. Rodar novamente no próximo fechamento mensal.
