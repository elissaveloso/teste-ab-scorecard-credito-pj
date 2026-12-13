-- =====================================================================
-- 05 | Maturidade das safras na data-base
-- Uma safra só entra na métrica primária (Ever 90 MOB 6) depois de
-- completar 6 meses de vida. Antes disso, só dá para ler indicadores
-- antecipados (FPD30, Ever 30 MOB 3).
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, mob_maturacao FROM experimento
),
safras AS (
    SELECT
        c.safra,
        d.grupo_teste,
        COUNT(*) AS contratos,
        (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
      - (CAST(substr(c.safra, 1, 4) AS INTEGER) * 12 + CAST(substr(c.safra, 6, 2) AS INTEGER)) AS mob_na_data_base,
        prm.mob_maturacao
    FROM contratos c
    JOIN decisoes d ON d.id_proposta = c.id_proposta
    CROSS JOIN params prm
    WHERE c.data_liberacao <= prm.data_base
    GROUP BY c.safra, d.grupo_teste
)
SELECT
    safra,
    SUM(CASE WHEN grupo_teste = 'CAMPEAO'    THEN contratos ELSE 0 END) AS contratos_campeao,
    SUM(CASE WHEN grupo_teste = 'DESAFIANTE' THEN contratos ELSE 0 END) AS contratos_desafiante,
    MAX(mob_na_data_base)                                               AS mob_na_data_base,
    CASE WHEN MAX(mob_na_data_base) >= MAX(mob_maturacao) THEN 'MADURA'
         ELSE 'IMATURA (só leitura antecipada)' END                     AS status
FROM safras
GROUP BY safra
ORDER BY safra;
