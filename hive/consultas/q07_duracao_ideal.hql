-- Q07 | Desempenho por duração do vídeo
-- Pergunta da clínica: que formato (Shorts, curto, longo) gera mais alcance e engajamento?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    faixa_duracao,
    COUNT(*)                                                     AS qtd_videos,
    CAST(percentile_approx(CAST(views AS DOUBLE), 0.5) AS BIGINT) AS mediana_views,
    CAST(ROUND(AVG(views), 0) AS BIGINT)                         AS media_views,
    ROUND(100 * SUM(likes + comentarios) / SUM(views), 2)        AS taxa_engajamento_pct
FROM (
    SELECT views, likes, comentarios,
           CASE WHEN duracao_seg <= 60   THEN '1-Shorts (até 1 min)'
                WHEN duracao_seg <= 240  THEN '2-Curto (1-4 min)'
                WHEN duracao_seg <= 1200 THEN '3-Médio (4-20 min)'
                WHEN duracao_seg <= 3600 THEN '4-Longo (20-60 min)'
                ELSE                          '5-Muito longo (60+ min)' END AS faixa_duracao
    FROM videos
) f
GROUP BY faixa_duracao
ORDER BY faixa_duracao;
