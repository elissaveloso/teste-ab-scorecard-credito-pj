# Dicionário de dados — `dados/credito_ab.db` (SQLite)

Todos os dados são **fictícios**. Datas em texto `AAAA-MM-DD`; meses e safras em `AAAA-MM`.

```
empresas ─┬─ atribuicao                (1 empresa → 1 braço)
          └─ propostas ─┬─ scores      (v1 e v2 para todas)
                        ├─ decisoes    (o que a esteira decidiu)
                        └─ contratos ── desempenho_mensal (1 linha por mês de vida)

experimento · politica_faixas · scorecard_pontos · base_desenvolvimento  (tabelas de apoio)
```

## experimento
Parâmetros do teste (uma linha).

| Coluna | Descrição |
|---|---|
| id_experimento | Código do teste (`AB-SCORE-PJ-01`) |
| data_inicio, data_fim | Período de entrada de propostas |
| data_base | Último fechamento de desempenho disponível |
| pct_desafiante | % de empresas sorteadas para o desafiante |
| sal_randomizacao | Texto usado no hash do sorteio |
| corte_v1, corte_v2 | Corte de aprovação de cada score |
| taxa_aprov_calibracao_v1/v2 | Aprovação de cada score no mês de calibração |
| mob_maturacao, dias_atraso_mau | Definição da métrica primária (6 e 90) |

## politica_faixas
| Coluna | Descrição |
|---|---|
| versao | `v1` ou `v2` |
| faixa | A (menor risco) a D |
| score_min | Score mínimo da faixa (na faixa D, é o próprio corte) |
| mult_limite | Limite = multiplicador × faturamento mensal |
| taxa_am | Taxa de juros ao mês |
| pct_contrata | Premissa de conversão usada na simulação |

## empresas
| Coluna | Descrição |
|---|---|
| id_empresa | Identificador fictício (`EMP-0000001`) |
| porte | MEI, ME ou EPP |
| setor | Comercio, Servicos, Industria, Construcao |
| regiao | Região do Brasil |

## atribuicao
| Coluna | Descrição |
|---|---|
| id_empresa | Empresa |
| id_experimento | Teste |
| grupo_teste | `CAMPEAO` ou `DESAFIANTE` |

## propostas
Foto da empresa no dia do pedido.

| Coluna | Descrição |
|---|---|
| id_proposta | Identificador (`PRP-0000001`) |
| id_empresa | Empresa (pode repetir: empresas que pediram de novo) |
| data_proposta, mes_proposta | Data e mês do pedido |
| idade_empresa_meses | Tempo de CNPJ aberto |
| faturamento_mensal | Faturamento mensal informado (R$) |
| restricoes_bureau | Quantidade de restrições em bureau |
| consultas_90d | Consultas de crédito nos últimos 90 dias |
| endividamento_pct | Dívida / faturamento anual |
| socio_com_restricao | 1 se algum sócio tem restrição |
| regularidade_recebimentos | Estabilidade dos recebimentos Pix/cartão em 6 meses (0 a 1). **Só o v2 usa** |
| tendencia_faturamento_6m | Variação do faturamento observado em 6 meses. **Só o v2 usa** |
| valor_solicitado | Valor pedido (R$) |
| prazo_meses | 12, 18 ou 24 |

## scores
| Coluna | Descrição |
|---|---|
| id_proposta | Proposta |
| score_v1, score_v2 | Os dois scores (0 a 1000; maior = menor risco), calculados para todas as propostas |

## decisoes
| Coluna | Descrição |
|---|---|
| id_proposta | Proposta |
| grupo_teste | Braço da empresa |
| score_versao | Score que decidiu (`v1` no campeão, `v2` no desafiante) |
| score_decisao | Valor desse score |
| corte_aplicado | Corte usado |
| decisao | `APROVADO` ou `REPROVADO` |
| motivo_reprovacao | `IDADE_MINIMA`, `RESTRICOES_BUREAU` ou `SCORE_ABAIXO_CORTE` |
| faixa_risco | A a D (só aprovados) |
| valor_aprovado | Menor valor entre o pedido e o limite da faixa |
| taxa_am | Taxa da faixa |
| contratou | 1 se o cliente aceitou a oferta |

## contratos
| Coluna | Descrição |
|---|---|
| id_contrato | Identificador (`CTR-0000001`) |
| id_proposta | Proposta de origem |
| data_liberacao | Data do desembolso |
| safra | Mês da liberação |
| valor_liberado, taxa_am, prazo_meses | Condições do contrato (tabela Price) |

## desempenho_mensal
Fechamento mensal da carteira, uma linha por contrato por mês de vida.

| Coluna | Descrição |
|---|---|
| id_contrato | Contrato |
| mob | Month on book: 1 = primeiro mês depois da liberação |
| data_ref | Último dia do mês de referência |
| dias_atraso | Dias de atraso no fechamento |
| saldo_devedor | Saldo devedor no fechamento (R$) |

## scorecard_pontos
Tabela de pontos dos dois scorecards (uma linha por faixa de cada variável).

| Coluna | Descrição |
|---|---|
| versao, variavel, faixa | Identificação da faixa |
| qtd, taxa_mau | Volume e taxa de maus na base de treino |
| woe | Weight of Evidence = ln(% bons / % maus) |
| iv_parcial | Contribuição da faixa para o Information Value |
| pontos | Pontos que a faixa soma ao score |

## base_desenvolvimento
Amostra histórica usada para desenvolver os scores e como referência do PSI.

| Coluna | Descrição |
|---|---|
| id_empresa | Identificador histórico (`HIST-…`) |
| amostra | `treino` (70%) ou `validacao` (30%) |
| score_v1, score_v2 | Scores calculados |
| mau | 1 = Ever 90 MOB 6 |
