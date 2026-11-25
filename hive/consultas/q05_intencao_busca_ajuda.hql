-- Q05 | Comentários que demonstram intenção de buscar ajuda profissional, por tema
-- Pergunta da clínica: em quais temas o público mais fala em terapia, psicólogo ou tratamento?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT
    v.tema,
    COUNT(*)                     AS total_comentarios,
    COUNT(DISTINCT c.autor_hash) AS autores_distintos,
    SUM(CASE WHEN lower(c.texto) RLIKE
        '(psic[oó]log|terapia|terapeuta|psiquiatr|ajuda profissional|tratamento|consulta|preciso de ajuda|procurar ajuda|acompanhamento)'
        THEN 1 ELSE 0 END)       AS comentarios_busca_ajuda,
    ROUND(100 * SUM(CASE WHEN lower(c.texto) RLIKE
        '(psic[oó]log|terapia|terapeuta|psiquiatr|ajuda profissional|tratamento|consulta|preciso de ajuda|procurar ajuda|acompanhamento)'
        THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_busca_ajuda
FROM comentarios c
JOIN videos v ON c.video_id = v.video_id
GROUP BY v.tema
ORDER BY pct_busca_ajuda DESC;
