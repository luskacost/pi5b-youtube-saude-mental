-- Q08 | Canais de referência (concorrência e inspiração) - top 5 por tema
-- Pergunta da clínica: quem já fala bem desses temas e pode servir de referência?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT tema, posicao, canal_titulo, qtd_videos, total_views, taxa_engajamento_pct
FROM (
    SELECT tema, canal_titulo, qtd_videos, total_views, taxa_engajamento_pct,
           ROW_NUMBER() OVER (PARTITION BY tema ORDER BY total_views DESC) AS posicao
    FROM (
        SELECT tema, canal_id, MAX(canal_titulo) AS canal_titulo,
               COUNT(*) AS qtd_videos, SUM(views) AS total_views,
               ROUND(100 * SUM(likes + comentarios) / SUM(views), 2) AS taxa_engajamento_pct
        FROM videos
        GROUP BY tema, canal_id
    ) por_canal
) ranking
WHERE posicao <= 5
ORDER BY tema, posicao;
