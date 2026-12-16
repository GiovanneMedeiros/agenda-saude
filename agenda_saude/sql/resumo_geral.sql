-- Números principais do período.
-- :especialidades é uma lista em JSON, ou NULL para trazer todas.
WITH filtradas AS (
    SELECT *
    FROM consultas
    WHERE data BETWEEN :inicio AND :fim
      AND (:especialidades IS NULL
           OR especialidade IN (SELECT value FROM json_each(:especialidades)))
)
SELECT
    COUNT(*)                                    AS total,
    COALESCE(SUM(status = 'realizada'), 0)      AS realizadas,
    COALESCE(SUM(status = 'falta'), 0)          AS faltas,
    COALESCE(SUM(status = 'cancelada'), 0)      AS canceladas,
    COUNT(DISTINCT medico || '|' || data)       AS dias_de_agenda
FROM filtradas;
