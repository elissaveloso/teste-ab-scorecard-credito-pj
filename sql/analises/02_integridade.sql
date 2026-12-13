-- =====================================================================
-- 02 | Checagens de integridade do experimento
-- Todas as linhas devem mostrar qtd_problemas = 0.
-- =====================================================================
SELECT 'Empresa com propostas nos dois braços' AS verificacao, COUNT(*) AS qtd_problemas
FROM (
    SELECT p.id_empresa
    FROM propostas p
    JOIN decisoes d ON d.id_proposta = p.id_proposta
    GROUP BY p.id_empresa
    HAVING COUNT(DISTINCT d.grupo_teste) > 1
)
UNION ALL
SELECT 'Decisão em braço diferente do sorteado', COUNT(*)
FROM decisoes d
JOIN propostas p  ON p.id_proposta = d.id_proposta
JOIN atribuicao a ON a.id_empresa = p.id_empresa
WHERE d.grupo_teste <> a.grupo_teste
UNION ALL
SELECT 'Braço decidido com o score errado', COUNT(*)
FROM decisoes
WHERE (grupo_teste = 'DESAFIANTE' AND score_versao <> 'v2')
   OR (grupo_teste = 'CAMPEAO'    AND score_versao <> 'v1')
UNION ALL
SELECT 'Proposta sem os dois scores (modo sombra falhou)', COUNT(*)
FROM propostas p
LEFT JOIN scores s ON s.id_proposta = p.id_proposta
WHERE s.score_v1 IS NULL OR s.score_v2 IS NULL
UNION ALL
SELECT 'Aprovada abaixo do corte', COUNT(*)
FROM decisoes
WHERE decisao = 'APROVADO' AND score_decisao < corte_aplicado
UNION ALL
SELECT 'Contrato de proposta reprovada', COUNT(*)
FROM contratos c
JOIN decisoes d ON d.id_proposta = c.id_proposta
WHERE d.decisao <> 'APROVADO';
