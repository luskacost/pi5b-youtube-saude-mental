-- Q03 | Temas emergentes: ritmo de publicação e audiência nos últimos 90 dias
--       comparados aos 270 dias anteriores (data de referência = vídeo mais recente)
-- Pergunta da clínica: que assuntos estão ganhando força agora?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

WITH ref AS (
    SELECT MAX(to_date(data_publicacao)) AS dref FROM videos
),
base AS (
    SELECT v.tema,
           datediff(r.dref, to_date(v.data_publicacao)) AS idade_dias,
           v.views
    FROM videos v CROSS JOIN ref r
),
janelas AS (
    SELECT tema,
           SUM(CASE WHEN idade_dias < 90 THEN 1 ELSE 0 END)                         AS videos_recentes,
           SUM(CASE WHEN idade_dias >= 90 AND idade_dias < 360 THEN 1 ELSE 0 END)   AS videos_anteriores,
           SUM(CASE WHEN idade_dias < 90 THEN views ELSE 0 END)                     AS views_recentes,
           SUM(CASE WHEN idade_dias >= 90 AND idade_dias < 360 THEN views ELSE 0 END) AS views_anteriores
    FROM base
    GROUP BY tema
)
SELECT
    tema,
    videos_recentes,
    videos_anteriores,
    ROUND(videos_recentes / 3.0, 1)                                   AS videos_por_mes_recente,
    ROUND(videos_anteriores / 9.0, 1)                                 AS videos_por_mes_anterior,
    ROUND(100 * ((videos_recentes / 3.0) / (videos_anteriores / 9.0) - 1), 1) AS crescimento_publicacoes_pct,
    ROUND(100 * ((views_recentes / 3.0) / (views_anteriores / 9.0) - 1), 1)   AS crescimento_views_pct
FROM janelas
ORDER BY crescimento_publicacoes_pct DESC;
