-- =====================================================================
-- 06 | Inadimplência por braço — a pergunta principal do teste
--   * Ever 90 MOB 6 (primária): chegou a 90+ dias de atraso em algum
--     momento dos 6 primeiros meses. Só contratos com 6+ meses de vida.
--   * Ever 30 MOB 3 e FPD30 (antecipadas): saem antes, servem de alerta.
-- O desempenho é "congelado" na data-base: linhas posteriores são ignoradas.
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, mob_maturacao, dias_atraso_mau
    FROM experimento
),
contratos_base AS (
    SELECT
        c.id_contrato,
        d.grupo_teste,
        (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
      - (CAST(strftime('%Y', c.data_liberacao) AS INTEGER) * 12 + CAST(strftime('%m', c.data_liberacao) AS INTEGER))
            AS mob_atual
    FROM contratos c
    JOIN decisoes d ON d.id_proposta = c.id_proposta
    CROSS JOIN params prm
    WHERE c.data_liberacao <= prm.data_base
),
eventos AS (
    SELECT
        b.id_contrato,
        b.grupo_teste,
        b.mob_atual,
        MAX(CASE WHEN m.mob <= prm.mob_maturacao AND m.dias_atraso >= prm.dias_atraso_mau THEN 1 ELSE 0 END) AS ever90_mob6,
        MAX(CASE WHEN m.mob <= 3 AND m.dias_atraso >= 30 THEN 1 ELSE 0 END)                                  AS ever30_mob3,
        MAX(CASE WHEN m.mob = 1  AND m.dias_atraso >= 30 THEN 1 ELSE 0 END)                                  AS fpd30
    FROM contratos_base b
    CROSS JOIN params prm
    LEFT JOIN desempenho_mensal m
           ON m.id_contrato = b.id_contrato
          AND m.data_ref <= prm.data_base
    GROUP BY b.id_contrato, b.grupo_teste, b.mob_atual
)
SELECT '1. Ever90 MOB6 (primária)' AS metrica, grupo_teste,
       COUNT(*) AS contratos, SUM(ever90_mob6) AS eventos, ROUND(AVG(ever90_mob6), 5) AS taxa
FROM eventos, params WHERE mob_atual >= params.mob_maturacao
GROUP BY grupo_teste
UNION ALL
SELECT '2. Ever30 MOB3 (antecipada)', grupo_teste,
       COUNT(*), SUM(ever30_mob3), ROUND(AVG(ever30_mob3), 5)
FROM eventos WHERE mob_atual >= 3
GROUP BY grupo_teste
UNION ALL
SELECT '3. FPD30 (antecipada)', grupo_teste,
       COUNT(*), SUM(fpd30), ROUND(AVG(fpd30), 5)
FROM eventos WHERE mob_atual >= 1
GROUP BY grupo_teste
ORDER BY metrica, grupo_teste;
