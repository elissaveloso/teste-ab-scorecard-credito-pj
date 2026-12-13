-- =====================================================================
-- 07 | Inadimplência por safra e braço
-- Ever 90 MOB 6 só aparece nas safras maduras; FPD30 aparece em todas.
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, mob_maturacao, dias_atraso_mau
    FROM experimento
),
eventos AS (
    SELECT
        c.safra,
        d.grupo_teste,
        (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
      - (CAST(strftime('%Y', c.data_liberacao) AS INTEGER) * 12 + CAST(strftime('%m', c.data_liberacao) AS INTEGER))
            AS mob_atual,
        MAX(CASE WHEN m.mob <= prm.mob_maturacao AND m.dias_atraso >= prm.dias_atraso_mau THEN 1 ELSE 0 END) AS ever90_mob6,
        MAX(CASE WHEN m.mob = 1 AND m.dias_atraso >= 30 THEN 1 ELSE 0 END) AS fpd30
    FROM contratos c
    JOIN decisoes d ON d.id_proposta = c.id_proposta
    CROSS JOIN params prm
    LEFT JOIN desempenho_mensal m ON m.id_contrato = c.id_contrato AND m.data_ref <= prm.data_base
    WHERE c.data_liberacao <= prm.data_base
    GROUP BY c.id_contrato, c.safra, d.grupo_teste
)
SELECT
    safra,
    grupo_teste,
    COUNT(*)                                                         AS contratos,
    ROUND(AVG(CASE WHEN mob_atual >= 1 THEN fpd30 END), 5)          AS fpd30,
    ROUND(AVG(CASE WHEN mob_atual >= (SELECT mob_maturacao FROM params)
                   THEN ever90_mob6 END), 5)                         AS ever90_mob6
FROM eventos
GROUP BY safra, grupo_teste
ORDER BY safra, grupo_teste;
