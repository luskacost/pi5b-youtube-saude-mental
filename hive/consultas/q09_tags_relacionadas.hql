-- Q09 | Tags (palavras-chave) mais usadas pelos criadores, excluindo o próprio termo buscado
-- Pergunta da clínica: que assuntos relacionados aparecem junto dos temas principais?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT tag, COUNT(DISTINCT video_id) AS qtd_videos, SUM(views) AS total_views
FROM (
    SELECT video_id, views, termo_busca, trim(lower(t.tag)) AS tag
    FROM videos
    LATERAL VIEW explode(split(tags, '\\|')) t AS tag
) x
WHERE tag <> '' AND tag <> 'tag' AND tag <> lower(termo_busca)
GROUP BY tag
HAVING COUNT(DISTINCT video_id) >= 3
ORDER BY qtd_videos DESC, total_views DESC
LIMIT 40;
