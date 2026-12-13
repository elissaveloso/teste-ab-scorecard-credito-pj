-- =====================================================================
-- 03 | Funil por braço: aprovação, motivos de reprovação e conversão
-- Guardrail: a aprovação do desafiante não pode ficar mais de 2 p.p.
-- distante da do campeão (o corte do v2 foi calibrado para isso).
-- =====================================================================
WITH params AS (
    SELECT COALESCE(:data_base, data_base) AS data_base FROM experimento
)
SELECT
    d.grupo_teste,
    COUNT(*)                                                           AS propostas,
    SUM(d.decisao = 'APROVADO')                                        AS aprovadas,
    ROUND(AVG(d.decisao = 'APROVADO'), 4)                              AS taxa_aprovacao,
    SUM(d.motivo_reprovacao = 'IDADE_MINIMA')                          AS repr_idade_minima,
    SUM(d.motivo_reprovacao = 'RESTRICOES_BUREAU')                     AS repr_restricoes,
    SUM(d.motivo_reprovacao = 'SCORE_ABAIXO_CORTE')                    AS repr_score,
    SUM(d.contratou)                                                   AS contratadas,
    ROUND(1.0 * SUM(d.contratou) / SUM(d.decisao = 'APROVADO'), 4)     AS taxa_conversao,
    ROUND(AVG(CASE WHEN d.decisao = 'APROVADO' THEN d.valor_aprovado END), 2) AS ticket_medio_aprovado,
    ROUND(AVG(CASE WHEN d.decisao = 'APROVADO' THEN d.taxa_am END), 5)        AS taxa_media_am
FROM decisoes d
JOIN propostas p ON p.id_proposta = d.id_proposta
CROSS JOIN params prm
WHERE p.data_proposta <= prm.data_base
GROUP BY d.grupo_teste
ORDER BY d.grupo_teste;
