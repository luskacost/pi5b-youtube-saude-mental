-- Q04 | Palavras mais frequentes nos comentários, por tema (top 15)
-- Pergunta da clínica: com que palavras o público descreve o que sente e o que procura?
USE pi5b_saude_mental;
SET hive.strict.checks.cartesian.product=false;
SET hive.mapred.mode=nonstrict;

SELECT tema, palavra, frequencia, posicao
FROM (
    SELECT tema, palavra, frequencia,
           ROW_NUMBER() OVER (PARTITION BY tema ORDER BY frequencia DESC, palavra) AS posicao
    FROM (
        SELECT v.tema, w.palavra, COUNT(*) AS frequencia
        FROM (
            SELECT c.video_id, t.palavra
            FROM comentarios c
            LATERAL VIEW explode(
                split(regexp_replace(lower(c.texto), '[^a-záàâãéêíóôõúüç]+', ' '), ' ')
            ) t AS palavra
        ) w
        JOIN videos v ON w.video_id = v.video_id
        LEFT JOIN stopwords s ON w.palavra = s.palavra
        WHERE s.palavra IS NULL
          AND length(w.palavra) >= 4
        GROUP BY v.tema, w.palavra
    ) contagem
) ranking
WHERE posicao <= 15
ORDER BY tema, posicao;
