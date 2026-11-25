-- Q02 | Evolução mensal de publicações e visualizações por tema
-- Pergunta da clínica: o interesse por cada tema está subindo ou caindo ao longo do ano?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    ano_mes,
    tema,
    COUNT(*)    AS qtd_videos,
    SUM(views)  AS total_views
FROM videos
GROUP BY ano_mes, tema
ORDER BY ano_mes, tema;
