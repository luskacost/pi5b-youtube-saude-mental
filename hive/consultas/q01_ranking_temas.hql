-- Q01 | Ranking de temas de saúde mental por alcance e engajamento
-- Pergunta da clínica: quais assuntos o público mais procura e assiste?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    tema,
    COUNT(*)                                                 AS qtd_videos,
    COUNT(DISTINCT canal_id)                                 AS qtd_canais,
    SUM(views)                                               AS total_views,
    CAST(ROUND(AVG(views), 0) AS BIGINT)                     AS media_views,
    CAST(percentile_approx(CAST(views AS DOUBLE), 0.5) AS BIGINT) AS mediana_views,
    SUM(likes)                                               AS total_likes,
    SUM(comentarios)                                         AS total_comentarios,
    ROUND(100 * SUM(likes + comentarios) / SUM(views), 2)    AS taxa_engajamento_pct
FROM videos
GROUP BY tema
ORDER BY total_views DESC;
