-- Taxa de falta agrupada por uma dimensão.
-- {dimensao} e {ordem} vêm de uma lista fechada em metricas.py, nunca do usuário.
-- Canceladas ficam de fora: quem cancelou avisou, não faltou.
SELECT
    {dimensao}                                  AS grupo,
    SUM(status = 'falta')                       AS faltas,
    COUNT(*)                                    AS consultas,
    1.0 * SUM(status = 'falta') / COUNT(*)      AS taxa_falta
FROM consultas
WHERE status <> 'cancelada'
  AND data BETWEEN :inicio AND :fim
  AND (:especialidades IS NULL
       OR especialidade IN (SELECT value FROM json_each(:especialidades)))
GROUP BY grupo
ORDER BY {ordem};
