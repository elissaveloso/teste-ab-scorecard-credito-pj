-- =====================================================================
-- 01 | Divisão entre os braços (checagem de SRM — Sample Ratio Mismatch)
-- Pergunta: a proporção de empresas em cada braço bate com o desenho 80/20?
-- Se não bater, o sorteio ou a esteira têm problema e o teste não vale.
-- Parâmetro :data_base (AAAA-MM-DD). Vazio = data-base do experimento.
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base, pct_desafiante
    FROM experimento
)
SELECT
    a.grupo_teste,
    COUNT(DISTINCT p.id_empresa)                                     AS empresas,
    COUNT(*)                                                         AS propostas,
    ROUND(100.0 * COUNT(DISTINCT p.id_empresa)
          / SUM(COUNT(DISTINCT p.id_empresa)) OVER (), 2)            AS pct_empresas_observado,
    CASE a.grupo_teste WHEN 'DESAFIANTE' THEN prm.pct_desafiante
                       ELSE 100 - prm.pct_desafiante END             AS pct_esperado
FROM propostas p
JOIN atribuicao a ON a.id_empresa = p.id_empresa
CROSS JOIN params prm
WHERE p.data_proposta <= prm.data_base
GROUP BY a.grupo_teste
ORDER BY a.grupo_teste;
