# Plano do experimento — AB-SCORE-PJ-01

> Documento escrito **antes** de o teste entrar no ar (registro prévio). Tudo o que está aqui foi decidido antes de olhar qualquer resultado: métricas, amostra, data de leitura e regra de decisão. Mudar essas regras depois de ver os números invalida o teste.
>
> Cenário e dados **fictícios**, criados para estudo.

## 1. Contexto

A carteira de capital de giro PJ (MEI, ME e EPP) aprova hoje com o **score v1**, que usa dados cadastrais e de bureau. A área de modelagem desenvolveu o **score v2**, que acrescenta dois dados transacionais de recebimentos (Pix e cartão):

- `regularidade_recebimentos`: quão estáveis são as entradas da empresa nos últimos 6 meses (0 a 1);
- `tendencia_faturamento_6m`: crescimento ou queda do faturamento observado.

Na amostra de validação, o v2 ordena melhor o risco (Gini 0,588 contra 0,511 do v1). Só que um ganho de Gini no desenvolvimento não garante ganho na carteira real: a população muda, a esteira pode ter falhas e o efeito sobre a perda precisa ser medido. Por isso o v2 entra como **desafiante** num teste controlado.

## 2. Pergunta e hipóteses

**Pergunta:** aprovando o mesmo volume, o v2 escolhe clientes que pagam melhor?

- **H0:** a taxa de Ever 90 MOB 6 do desafiante é igual à do campeão.
- **H1:** as taxas são diferentes (teste bicaudal; o v2 pode piorar).

## 3. Desenho

| Item | Decisão |
|---|---|
| Tipo | Champion x Challenger (teste A/B com divisão desigual) |
| Unidade de sorteio | **Empresa** (`id_empresa`), não a proposta |
| Mecanismo | `hash(sal + id_empresa) mod 100 < 20` → desafiante |
| Divisão | 80% campeão (v1) / 20% desafiante (v2) |
| Período de entrada | 01/09/2025 a 31/08/2026 (12 safras) |
| População | Todas as propostas de capital de giro PJ do período |
| Modo sombra | Os dois scores são calculados para **todas** as propostas e gravados na tabela `scores` |

**Por que sortear por empresa:** uma empresa reprovada que pede de novo precisa cair no mesmo braço. Se o sorteio fosse por proposta, ela poderia ser reprovada pelo v1 e aprovada pelo v2 na tentativa seguinte, contaminando os dois grupos.

**Por que 80/20:** o desafiante ainda não foi provado. Expor só 20% da carteira limita o prejuízo se ele for pior. O custo é precisar de mais tempo para juntar amostra.

**Por que hash e não sorteio aleatório:** o hash é reproduzível (a mesma empresa sempre cai no mesmo braço) e auditável. Trocar o "sal" gera um sorteio novo e independente no próximo experimento.

## 4. O que muda e o que fica igual entre os braços

| Elemento | Campeão | Desafiante |
|---|---|---|
| Score que decide | v1 | v2 |
| Corte de aprovação | 510 | 515 (calibrado) |
| Pontos de corte das faixas A/B/C | 600 / 570 / 540 | 628 / 589 / 551 (calibrados) |
| Regras eliminatórias (idade < 6 meses; mais de 3 restrições) | iguais | iguais |
| Limite por faixa (× faturamento mensal) | iguais | iguais |
| Taxa de juros por faixa | iguais | iguais |

**Calibração (mês em modo sombra, ago/2025):** o corte do v2 foi escolhido para aprovar a mesma proporção que o v1 (58,1% x 57,8%). As faixas de preço do v2 foram ajustadas para ter a mesma distribuição de aprovados por faixa que o v1. Sem esse ajuste, o v2 colocaria mais gente na faixa A (os scores dele são mais espalhados) e daria desconto de juros sem querer. O teste passaria a medir "score + preço" ao mesmo tempo, sem conseguir separar um efeito do outro.

## 5. Métricas

| Tipo | Métrica | Definição | Quando sai |
|---|---|---|---|
| **Primária** | Ever 90 MOB 6 | % de contratos que chegaram a 90+ dias de atraso em algum momento dos 6 primeiros meses | 6 meses após a liberação |
| Antecipada | Ever 30 MOB 3 | 30+ dias de atraso até o 3º mês | 3 meses |
| Antecipada | FPD30 | 1ª parcela com 30+ dias de atraso | 1 mês |
| Guardrail | Taxa de aprovação | Diferença máxima de ±2 p.p. | imediato |
| Guardrail | Ticket médio aprovado | Diferença máxima de ±10% | imediato |
| Guardrail | Mix de porte dos aprovados | Diferença máxima de ±5 p.p. por porte | imediato |
| Financeira | Margem sobre o volume liberado | (juros − funding − perda) / valor liberado | 6 meses |
| Estabilidade | PSI de cada score | Produção x desenvolvimento, mensal | imediato |

As métricas antecipadas **não decidem** o teste: servem de alarme. A financeira usa premissas simplificadas (funding de 1,1% a.m., LGD de 70%) e entra como critério de "não piorar".

## 6. Tamanho de amostra e duração

| Parâmetro | Valor |
|---|---|
| Taxa de maus esperada no campeão | 5,6% (v1 aprovado no corte 510, amostra de validação) |
| Menor efeito que vale detectar (MDE) | −1,0 p.p. (5,6% → 4,6%) |
| Nível de significância (α) | 5%, bicaudal |
| Poder | 80% |
| Divisão | 80/20 |
| **Contratos maduros necessários** | **18.952 no campeão + 4.738 no desafiante = 23.690** |

Com cerca de 5.600 propostas por mês, 58% de aprovação e 89% de conversão, entram cerca de 2.900 contratos por safra. São necessárias **9 safras maduras**. O teste ficou aberto por 12 meses para ter folga e cobrir a sazonalidade.

**Data da leitura final:** o fechamento de **30/11/2026**, quando a safra de mai/2026 completa MOB 6.

O cálculo está em `src/analise.py → tamanho_amostra()` (aproximação normal com tamanho de efeito de Cohen, via `statsmodels`).

## 7. Regra de decisão (definida antes)

Na data de leitura, nesta ordem:

1. **Validade:** sem SRM (qui-quadrado, p ≥ 0,001), zero falhas de integridade e braços balanceados (|SMD| < 0,10). Se falhar → **INVESTIGAR**, sem ler resultado.
2. **Amostra:** contratos maduros ≥ o planejado nos dois braços. Se não → **AGUARDAR**.
3. **Promover o v2** somente se **todos** forem verdadeiros:
   - Ever 90 MOB 6 do desafiante menor que o do campeão, com p < 0,05;
   - os três guardrails respeitados;
   - margem sobre o volume do desafiante ≥ a do campeão.
4. Se o v2 for **pior** com significância → **ENCERRAR** o desafiante.
5. Qualquer outro caso → **MANTER O CAMPEÃO**.

## 8. Regras de segurança (parada antecipada)

O teste pode ser interrompido antes da data de leitura **apenas** por segurança, nunca porque "já deu certo":

- FPD30 do desafiante mais de 1 p.p. acima do campeão em 2 safras seguidas;
- SRM detectado (a esteira está quebrada);
- PSI de algum score acima de 0,25 (a população mudou muito).

Olhar o p-valor todo mês e parar na primeira vez que ele ficar abaixo de 5% (*peeking*) aumenta muito a chance de falso positivo. Os fechamentos intermediários servem para monitorar, não para decidir.

## 9. Monitoramento mensal e critérios de atualização

O script `python -m src.relatorio_mensal --data-base AAAA-MM-DD` roda depois de cada fechamento de carteira e gera `relatorios/relatorio_AAAA-MM.md`.

| O que acompanhar | Frequência | Alerta |
|---|---|---|
| Divisão entre braços (SRM) | mensal | p < 0,001 → crítico |
| Integridade (consulta 02) | mensal | qualquer valor > 0 → crítico |
| FPD30 por safra | mensal | desafiante > campeão + 1 p.p. em 2 safras → crítico |
| PSI do v1 e do v2 | mensal | > 0,10 atenção; > 0,25 crítico |
| Aprovação, ticket e mix de porte | mensal | fora dos guardrails → atenção (ticket: aviso a partir de 80% do limite) |
| Ever 90 MOB 6 | mensal, mas **só decide** na data de leitura | — |

**Quando atualizar este plano:** somente antes de o teste começar, ou se uma regra de segurança for disparada. Nesse caso, registrar a mudança, o motivo e a data no fim deste documento.

## 10. Depois da decisão

- **Se promover:** rollout gradual (50% das empresas por 2 meses e depois 100%), com um grupo de controle permanente de 5% no v1 para medir a degradação do modelo ao longo do tempo.
- **Próximo desafiante sugerido:** o v2 com corte mais baixo, buscando mais aprovação com a mesma inadimplência do v1. É a outra ponta da curva de estratégia.

## 11. Riscos e limitações conhecidos

- **Inferência de rejeitados:** no desenvolvimento, o desempenho de quem foi reprovado é desconhecido. Na simulação, essa informação foi gerada para todos (é uma simplificação didática).
- **População truncada:** dentro de cada braço, só se observa quem a política daquele braço aprovou. O swap-set e o modo sombra existem para contornar isso.
- **Defasagem:** a métrica primária leva 6 meses para maturar. Se o mercado mudar no meio do teste, os dois braços são afetados igualmente (a randomização protege a comparação), mas o resultado pode não se repetir em outro cenário.
- **Premissas financeiras simplificadas:** sem cura após 90 dias, sem recuperação e sem desconto a valor presente.

## Registro de alterações

| Data | Alteração | Motivo |
|---|---|---|
| 2025-08-31 | Versão inicial | — |
