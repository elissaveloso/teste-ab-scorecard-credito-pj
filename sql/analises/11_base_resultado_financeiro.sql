-- =====================================================================
-- 11 | Base para o resultado financeiro projetado (contratos maduros)
-- Traz, por contrato, o MOB em que chegou a 90+ dias (se chegou) e o saldo
-- naquele momento (exposição no default). O cálculo de juros, funding e
-- perda é feito em Python (src/analise.py).
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, mob_maturacao, dias_atraso_mau
    FROM experimento
),
maduros AS (
    SELECT c.*, d.grupo_teste
    FROM contratos c
    JOIN decisoes d ON d.id_proposta = c.id_proposta
    CROSS JOIN params prm
    WHERE (CAST(strftime('%Y', prm.data_base) AS INTEGER) * 12 + CAST(strftime('%m', prm.data_base) AS INTEGER))
        - (CAST(strftime('%Y', c.data_liberacao) AS INTEGER) * 12 + CAST(strftime('%m', c.data_liberacao) AS INTEGER))
          >= prm.mob_maturacao
),
primeiro_90 AS (
    SELECT m.id_contrato, MIN(m.mob) AS mob_default
    FROM desempenho_mensal m
    CROSS JOIN params prm
    WHERE m.dias_atraso >= prm.dias_atraso_mau AND m.data_ref <= prm.data_base
    GROUP BY m.id_contrato
)
SELECT
    ma.id_contrato,
    ma.id_proposta,
    ma.grupo_teste,
    ma.safra,
    ma.valor_liberado,
    ma.taxa_am,
    ma.prazo_meses,
    p9.mob_default,
    dm.saldo_devedor AS saldo_no_default
FROM maduros ma
LEFT JOIN primeiro_90 p9      ON p9.id_contrato = ma.id_contrato
LEFT JOIN desempenho_mensal dm ON dm.id_contrato = ma.id_contrato AND dm.mob = p9.mob_default;
