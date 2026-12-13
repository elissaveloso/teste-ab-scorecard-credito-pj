-- =====================================================================
-- 10 | Guardrails de mix: participação de cada porte entre os aprovados
-- O desafiante não deve mudar a cara da carteira sem querer (ex.: cortar
-- MEI em massa). Limite do projeto: 5 p.p. por porte.
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base FROM experimento
),
aprovados AS (
    SELECT d.grupo_teste, e.porte, d.valor_aprovado
    FROM decisoes d
    JOIN propostas p ON p.id_proposta = d.id_proposta
    JOIN empresas e  ON e.id_empresa = p.id_empresa
    CROSS JOIN params prm
    WHERE d.decisao = 'APROVADO' AND p.data_proposta <= prm.data_base
)
SELECT
    porte,
    ROUND(100.0 * SUM(grupo_teste = 'CAMPEAO')    / (SELECT COUNT(*) FROM aprovados WHERE grupo_teste = 'CAMPEAO'), 2)    AS pct_campeao,
    ROUND(100.0 * SUM(grupo_teste = 'DESAFIANTE') / (SELECT COUNT(*) FROM aprovados WHERE grupo_teste = 'DESAFIANTE'), 2) AS pct_desafiante,
    ROUND(100.0 * SUM(grupo_teste = 'DESAFIANTE') / (SELECT COUNT(*) FROM aprovados WHERE grupo_teste = 'DESAFIANTE')
        - 100.0 * SUM(grupo_teste = 'CAMPEAO')    / (SELECT COUNT(*) FROM aprovados WHERE grupo_teste = 'CAMPEAO'), 2)    AS diferenca_pp
FROM aprovados
GROUP BY porte
ORDER BY porte;
