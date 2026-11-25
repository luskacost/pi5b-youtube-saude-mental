-- =====================================================================
-- PI V-B | Inteligência de mercado em saúde mental (YouTube) - Érica Clínica
-- 01 - Criação do banco e das tabelas externas sobre os arquivos do HDFS
-- Os arquivos são gravados em /pi5b/... pelo script src/carga_hdfs.py
-- =====================================================================

CREATE DATABASE IF NOT EXISTS pi5b_saude_mental
COMMENT 'Dados públicos do YouTube sobre saúde mental e psicologia';

USE pi5b_saude_mental;

-- Vídeos (1 linha por vídeo, já classificado por tema)
DROP TABLE IF EXISTS videos;
CREATE EXTERNAL TABLE videos (
    video_id        STRING,
    titulo          STRING,
    canal_id        STRING,
    canal_titulo    STRING,
    data_publicacao STRING  COMMENT 'yyyy-MM-dd HH:mm:ss (horário de Brasília)',
    ano_mes         STRING  COMMENT 'yyyy-MM',
    dia_semana      STRING  COMMENT '1-Seg ... 7-Dom',
    hora            INT,
    duracao_seg     INT,
    views           BIGINT,
    likes           BIGINT,
    comentarios     BIGINT,
    tema            STRING,
    termo_busca     STRING,
    tags            STRING  COMMENT 'tags separadas por |'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION '/pi5b/videos';

-- Comentários públicos (autor anonimizado por hash - LGPD)
DROP TABLE IF EXISTS comentarios;
CREATE EXTERNAL TABLE comentarios (
    comentario_id   STRING,
    video_id        STRING,
    autor_hash      STRING,
    texto           STRING,
    likes           INT,
    data_publicacao STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION '/pi5b/comentarios';

-- Lista de palavras ignoradas na análise de texto
DROP TABLE IF EXISTS stopwords;
CREATE EXTERNAL TABLE stopwords (
    palavra STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION '/pi5b/stopwords';

-- Conferência rápida
SELECT 'videos' AS tabela, COUNT(*) AS linhas FROM videos
UNION ALL SELECT 'comentarios', COUNT(*) FROM comentarios
UNION ALL SELECT 'stopwords', COUNT(*) FROM stopwords;
