-- =====================================================================
-- 08 | Curva de safra (vintage): % acumulado de contratos que chegaram a
-- 90+ dias até cada MOB. Cada ponto usa só contratos que já viveram
-- aquele MOB na data-base. Usa CTE recursiva para gerar os MOBs 1..12.
-- =====================================================================
WITH RECURSIVE params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, dias_atraso_mau FROM experimento
),
mobs(k) AS (
    SELECT 1
    UNION ALL
    SELECT k + 1 FROM mobs WHERE k < 12
),
por_contrato AS (
    SELECT
        c.id_contrato,
        d.grupo_teste,
        (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
      - (CAST(strftime('%Y', c.data_liberacao) AS INTEGER) * 12 + CAST(strftime('%m', c.data_liberacao) AS INTEGER))
            AS mob_atual,
        MIN(CASE WHEN m.dias_atraso >= prm.dias_atraso_mau THEN m.mob END) AS primeiro_mob_90
    FROM contratos c
    JOIN decisoes d ON d.id_proposta = c.id_proposta
    CROSS JOIN params prm
    LEFT JOIN desempenho_mensal m ON m.id_contrato = c.id_contrato AND m.data_ref <= prm.data_base
    WHERE c.data_liberacao <= prm.data_base
    GROUP BY c.id_contrato, d.grupo_teste
)
SELECT
    mobs.k                                                            AS mob,
    p.grupo_teste,
    COUNT(*)                                                          AS contratos_observados,
    ROUND(AVG(CASE WHEN p.primeiro_mob_90 <= mobs.k THEN 1.0 ELSE 0 END), 5) AS ever90_acumulado
FROM mobs
JOIN por_contrato p ON p.mob_atual >= mobs.k
GROUP BY mobs.k, p.grupo_teste
ORDER BY mobs.k, p.grupo_teste;
