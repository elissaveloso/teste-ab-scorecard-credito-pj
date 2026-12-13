-- =====================================================================
-- 04 | Taxa de aprovação por mês e braço (estabilidade ao longo do teste)
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base FROM experimento
)
SELECT
    p.mes_proposta,
    d.grupo_teste,
    COUNT(*)                                AS propostas,
    ROUND(AVG(d.decisao = 'APROVADO'), 4)   AS taxa_aprovacao
FROM propostas p
JOIN decisoes d ON d.id_proposta = p.id_proposta
CROSS JOIN params prm
WHERE p.data_proposta <= prm.data_base
GROUP BY p.mes_proposta, d.grupo_teste
ORDER BY p.mes_proposta, d.grupo_teste;
