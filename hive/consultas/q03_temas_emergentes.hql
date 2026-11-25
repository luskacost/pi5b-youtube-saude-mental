-- Q03 | Temas emergentes: últimos 90 dias × 9 meses anteriores (referência = vídeo mais recente)
-- Pergunta da clínica: que assuntos estão ganhando força agora?
--
-- A busca do YouTube favorece vídeos recentes, então contar publicações infla todos os temas.
-- Por isso usamos duas métricas que não dependem do volume total coletado:
--   * participação (%) do tema entre os vídeos de cada janela -> variação em pontos percentuais;
--   * mediana de visualizações por dia desde a publicação (velocidade de audiência).
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

WITH ref AS (
    SELECT MAX(to_date(data_publicacao)) AS dref FROM videos
),
base AS (
    SELECT v.tema, v.views,
           datediff(r.dref, to_date(v.data_publicacao)) AS idade_dias,
           CASE WHEN datediff(r.dref, to_date(v.data_publicacao)) < 90 THEN 'recente' ELSE 'anterior' END AS janela
    FROM videos v CROSS JOIN ref r
    WHERE datediff(r.dref, to_date(v.data_publicacao)) < 360
),
por_tema AS (
    SELECT tema, janela, COUNT(*) AS qtd_videos,
           percentile_approx(views / CASE WHEN idade_dias < 1 THEN 1 ELSE idade_dias END, 0.5) AS mediana_views_dia
    FROM base
    GROUP BY tema, janela
),
totais AS (
    SELECT janela, SUM(qtd_videos) AS total FROM por_tema GROUP BY janela
),
part AS (
    SELECT p.tema, p.janela, p.qtd_videos, p.mediana_views_dia,
           100.0 * p.qtd_videos / t.total AS participacao_pct
    FROM por_tema p JOIN totais t ON p.janela = t.janela
)
SELECT
    r.tema,
    r.qtd_videos                                         AS videos_recentes,
    a.qtd_videos                                         AS videos_anteriores,
    ROUND(r.participacao_pct, 1)                         AS participacao_recente_pct,
    ROUND(a.participacao_pct, 1)                         AS participacao_anterior_pct,
    ROUND(r.participacao_pct - a.participacao_pct, 1)    AS variacao_participacao_pp,
    CAST(ROUND(r.mediana_views_dia, 0) AS BIGINT)        AS mediana_views_dia_recentes,
    CAST(ROUND(a.mediana_views_dia, 0) AS BIGINT)        AS mediana_views_dia_anteriores
FROM part r
JOIN part a ON r.tema = a.tema AND r.janela = 'recente' AND a.janela = 'anterior'
ORDER BY variacao_participacao_pp DESC;
