-- =====================================================================
-- 09 | Análise de swap-set
-- Como os dois scores existem para todo mundo, dá para saber o que cada
-- política teria feito com cada empresa elegível:
--   * Ambos aprovam  -> não muda nada
--   * Swap-out       -> o v1 aprova, o v2 reprovaria  (observado no CAMPEÃO)
--   * Swap-in        -> o v1 reprova, o v2 aprovaria  (observado no DESAFIANTE)
--   * Ambos reprovam -> nunca observado
-- O v2 vale a pena se os swap-ins forem melhores pagadores que os swap-outs.
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, corte_v1, corte_v2,
           mob_maturacao, dias_atraso_mau
    FROM experimento
),
elegiveis AS (  -- passaram nas regras de política (iguais nos dois braços)
    SELECT
        p.id_proposta,
        d.grupo_teste,
        CASE
            WHEN s.score_v1 >= prm.corte_v1 AND s.score_v2 >= prm.corte_v2 THEN '1. Ambos aprovam'
            WHEN s.score_v1 >= prm.corte_v1                                 THEN '2. Swap-out (só v1 aprova)'
            WHEN s.score_v2 >= prm.corte_v2                                 THEN '3. Swap-in (só v2 aprova)'
            ELSE '4. Ambos reprovam'
        END AS quadrante
    FROM propostas p
    JOIN scores s   ON s.id_proposta = p.id_proposta
    JOIN decisoes d ON d.id_proposta = p.id_proposta
    CROSS JOIN params prm
    WHERE p.data_proposta <= prm.data_base
      AND COALESCE(d.motivo_reprovacao, '') NOT IN ('IDADE_MINIMA', 'RESTRICOES_BUREAU')
),
desempenho AS (  -- contratos maduros e se viraram maus
    SELECT
        c.id_proposta,
        MAX(CASE WHEN m.mob <= prm.mob_maturacao AND m.dias_atraso >= prm.dias_atraso_mau THEN 1 ELSE 0 END) AS mau
    FROM contratos c
    CROSS JOIN params prm
    JOIN desempenho_mensal m ON m.id_contrato = c.id_contrato AND m.data_ref <= prm.data_base
    WHERE (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
        - (CAST(strftime('%Y', c.data_liberacao) AS INTEGER) * 12 + CAST(strftime('%m', c.data_liberacao) AS INTEGER))
          >= prm.mob_maturacao
    GROUP BY c.id_proposta
)
SELECT
    e.quadrante,
    COUNT(*)                                                       AS propostas_elegiveis,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS pct_elegiveis,
    COUNT(dp.id_proposta)                                          AS contratos_maduros_observados,
    SUM(dp.mau)                                                    AS maus,
    ROUND(AVG(dp.mau), 5)                                          AS taxa_mau_observada,
    GROUP_CONCAT(DISTINCT CASE WHEN dp.id_proposta IS NOT NULL THEN e.grupo_teste END) AS observado_em
FROM elegiveis e
LEFT JOIN desempenho dp ON dp.id_proposta = e.id_proposta
GROUP BY e.quadrante
ORDER BY e.quadrante;
