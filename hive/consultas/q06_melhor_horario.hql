-- Q06 | Desempenho por dia da semana e faixa horária de publicação
-- Pergunta da clínica: quando publicar conteúdo para ter mais alcance?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    dia_semana,
    CASE WHEN hora < 6  THEN '1-Madrugada (0-5h)'
         WHEN hora < 12 THEN '2-Manhã (6-11h)'
         WHEN hora < 18 THEN '3-Tarde (12-17h)'
         ELSE                '4-Noite (18-23h)' END            AS faixa_horaria,
    COUNT(*)                                                    AS qtd_videos,
    CAST(percentile_approx(CAST(views AS DOUBLE), 0.5) AS BIGINT) AS mediana_views,
    ROUND(100 * SUM(likes + comentarios) / SUM(views), 2)       AS taxa_engajamento_pct
FROM videos
GROUP BY dia_semana,
         CASE WHEN hora < 6  THEN '1-Madrugada (0-5h)'
              WHEN hora < 12 THEN '2-Manhã (6-11h)'
              WHEN hora < 18 THEN '3-Tarde (12-17h)'
              ELSE                '4-Noite (18-23h)' END
ORDER BY dia_semana, faixa_horaria;
