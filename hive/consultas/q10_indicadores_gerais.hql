-- Q10 | Indicadores gerais da base (cartões do dashboard)
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    v.qtd_videos, v.qtd_canais, v.total_views, v.taxa_engajamento_pct,
    v.data_inicial, v.data_final,
    c.qtd_comentarios, c.autores_distintos
FROM (
    SELECT COUNT(*) AS qtd_videos, COUNT(DISTINCT canal_id) AS qtd_canais, SUM(views) AS total_views,
           ROUND(100 * SUM(likes + comentarios) / SUM(views), 2) AS taxa_engajamento_pct,
           MIN(to_date(data_publicacao)) AS data_inicial, MAX(to_date(data_publicacao)) AS data_final
    FROM videos
) v
CROSS JOIN (
    SELECT COUNT(*) AS qtd_comentarios, COUNT(DISTINCT autor_hash) AS autores_distintos
    FROM comentarios
) c;
