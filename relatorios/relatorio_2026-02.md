# Relatório mensal — Teste A/B de scorecard (AB-SCORE-PJ-01)

**Data-base:** 2026-02-28 · **Gerado em:** 2026-12-12 · **Desenho:** 80% campeão (score v1, corte 510) x 20% desafiante (score v2, corte 515)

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
| ❌ | Margem sobre volume não pior |

## Alertas de monitoramento

- **ATENÇÃO:** Ticket médio do desafiante -8,4% versus o campeão — perto do limite de ±10%.

## 1. Integridade do experimento

- Divisão de empresas: campeão 24.882 (80,03%) x desafiante 6.210 (19,97%). Teste de SRM: qui² = 0,014, p = 0,905.
- Maior diferença padronizada entre os braços: 0,026 (limite 0,10).
- Checagens da consulta 02: 0 problema(s).

## 2. Funil e guardrails

| Braço | Propostas | Aprovação | Conversão | Ticket médio aprovado | Taxa média a.m. |
|---|---|---|---|---|---|
| CAMPEAO | 25.496 | 57,78% | 88,92% | R$ 88.934 | 2,85% |
| DESAFIANTE | 6.361 | 57,57% | 88,61% | R$ 81.446 | 2,85% |

Diferença de aprovação: -0,21 p.p. (IC 95%: -1,57 p.p. a +1,15 p.p.). Ticket: -8,4%.

| Porte | % dos aprovados (campeão) | % dos aprovados (desafiante) | Diferença |
|---|---|---|---|
| EPP | 25,25% | 23,29% | -1,96 p.p. |
| ME | 42,88% | 42,90% | +0,02 p.p. |
| MEI | 31,87% | 33,81% | +1,94 p.p. |

## 3. Inadimplência

Amostra madura necessária (plano): 18.952 contratos no campeão e 4.738 no desafiante. Disponível: 0 e 0.

| Métrica | Contratos campeão | Taxa campeão | Contratos desafiante | Taxa desafiante | Diferença | IC 95% | p-valor |
|---|---|---|---|---|---|---|---|
| 2. Ever30 MOB3 (antecipada) | 6.387 | 8,53% | 1.544 | 9,00% | +0,47 p.p. | -1,11 p.p. a +2,05 p.p. | 0,5552 |
| 3. FPD30 (antecipada) | 10.612 | 3,54% | 2.614 | 3,02% | -0,52 p.p. | -1,27 p.p. a +0,22 p.p. | 0,1905 |

Nenhuma safra completou 6 meses: a métrica primária ainda não pode ser lida.

## 4. Maturidade das safras

0 de 6 safras maduras para Ever 90 MOB 6.

| Safra | Contratos campeão | Contratos desafiante | MOB na data-base | Status |
|---|---|---|---|---|
| 2025-09 | 2.090 | 548 | 5 | IMATURA (só leitura antecipada) |
| 2025-10 | 2.175 | 531 | 4 | IMATURA (só leitura antecipada) |
| 2025-11 | 2.122 | 465 | 3 | IMATURA (só leitura antecipada) |
| 2025-12 | 2.080 | 526 | 2 | IMATURA (só leitura antecipada) |
| 2026-01 | 2.145 | 544 | 1 | IMATURA (só leitura antecipada) |
| 2026-02 | 2.262 | 590 | 0 | IMATURA (só leitura antecipada) |

## 5. Swap-set (quem cada score aprovaria)

| Quadrante | Propostas elegíveis | % elegíveis | Contratos maduros observados | Taxa de maus observada | Observado em |
|---|---|---|---|---|---|
| 1. Ambos aprovam | 15.518 | 50,13% | 0 | — | — |
| 2. Swap-out (só v1 aprova) | 2.850 | 9,21% | 0 | — | — |
| 3. Swap-in (só v2 aprova) | 2.600 | 8,40% | 0 | — | — |
| 4. Ambos reprovam | 9.986 | 32,26% | 0 | — | — |

## 6. Resultado financeiro projetado (premissas fictícias)

Sem contratos maduros ainda.

## 7. Próximos passos

1. Não encerrar o teste antes da hora: olhar os números antes de a amostra madura existir aumenta o risco de falso positivo.
2. Seguir com os indicadores antecipados (FPD30, Ever 30 MOB 3) e os guardrails neste relatório.
3. Rodar novamente no próximo fechamento mensal.
