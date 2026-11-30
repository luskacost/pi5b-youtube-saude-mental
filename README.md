# Saúde mental no YouTube: inteligência de mercado para a Érica Clínica

**Projeto Integrador V-B · Big Data e Inteligência Artificial · PUC Goiás (2026)**
Autor: Lucas Guimarães · Professor: Thalles Bruno G. N. Santos

Esta solução de Big Data coleta dados públicos do YouTube sobre saúde mental e psicologia, armazena os dados no **Hadoop HDFS**, analisa com **Apache Hive (HiveQL)** e mostra os resultados em um **dashboard Streamlit**. O objetivo é ajudar a **Érica Clínica Multidisciplinar** (Goiânia/GO) a identificar os **temas em alta** e decidir que serviços oferecer, que conteúdos produzir e como se comunicar com o público.

![Arquitetura](docs/arquitetura.png)

### A solução em execução

![HDFS, Hive e dashboard em execução](docs/prints/evidencias.png)

| Etapa | Tecnologia | Arquivo |
|---|---|---|
| 1. Coleta | Python + YouTube Data API v3 | `src/coleta_youtube.py` |
| 2. Tratamento | Python (limpeza, anonimização LGPD, classificação de temas) | `src/tratamento.py` |
| 3. Armazenamento | Apache Hadoop HDFS (Docker) | `src/carga_hdfs.py` |
| 4. Análise | Apache Hive + 10 consultas HiveQL | `hive/01_criar_tabelas.hql`, `hive/consultas/q01..q10` |
| 5. Visualização | Streamlit + Plotly | `dashboard/app.py` |

---

## 1. Pré-requisitos (Windows)

1. **Docker Desktop** com WSL2: <https://www.docker.com/products/docker-desktop/>. Reserve pelo menos **4 GB de RAM** para o Docker (Settings → Resources).
2. **Python 3.10+**: <https://www.python.org/downloads/> (marque *Add python.exe to PATH* na instalação).
3. **Git** (opcional, para clonar o repositório).

> **Importante no Windows:** clone o repositório com quebras de linha LF. O arquivo `.gitattributes` já cuida disso. Se você baixou o ZIP e o Hive reclamar do arquivo `.env` ou dos `.hql`, rode `git config --global core.autocrlf input` e clone de novo.

## 2. Criar a chave da YouTube Data API (gratuita)

1. Acesse <https://console.cloud.google.com/> e crie um projeto (ex.: `pi5b-youtube`).
2. Menu **APIs e serviços → Biblioteca**, busque **YouTube Data API v3** e clique em **Ativar**.
3. Menu **APIs e serviços → Credenciais → Criar credenciais → Chave de API**. Copie a chave.
4. (Recomendado) Clique em **Restringir chave** e limite o uso à *YouTube Data API v3*.
5. Na pasta do projeto, copie `.env.example` para `.env` e cole a chave em `YOUTUBE_API_KEY`. Em `SALT_ANONIMIZACAO`, escreva qualquer frase longa.

A cota gratuita é de **10.000 unidades por dia**. A coleta padrão (14 termos) gasta cerca de 4.300 unidades. Se a cota acabar, o script salva o que já coletou e continua de onde parou no dia seguinte.

## 3. Instalação

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # se der erro de permissão: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
```

## 4. Subir o cluster Hadoop + Hive

```powershell
docker compose up -d
docker compose ps                      # todos os containers devem estar "running"
```

Espere **1 a 2 minutos** na primeira vez (o metastore do Hive demora para ficar pronto). Para conferir:

- HDFS: <http://localhost:9870>
- Hive: `docker exec -it hive-server beeline -u jdbc:hive2://localhost:10000 -n root -e "show databases;"`

## 5. Executar o pipeline

```powershell
python pipeline.py coletar     # 1. coleta do YouTube  -> data/raw/
python pipeline.py tudo        # 2. tratamento + 3. carga no HDFS + 4. consultas Hive -> results/
python pipeline.py dashboard   # 5. abre o dashboard em http://localhost:8501
```

Também dá para rodar etapa por etapa: `tratar`, `carregar`, `analisar`.

### Testar sem a chave da API (dados fictícios)

```powershell
python pipeline.py demo        # gera dados FICTÍCIOS marcados com [DEMO]
python pipeline.py tudo
python pipeline.py dashboard   # aparece um aviso vermelho de dados fictícios
```

Use isso só para testar o ambiente. **Antes da coleta real, apague `data/raw/*.jsonl`**, senão os dados de teste se misturam com os reais.

### Testar as consultas sem Docker (opcional)

`tests/validar_hql_spark.py` roda os mesmos arquivos `.hql` no Spark SQL com suporte a Hive (requer Java e `pip install pyspark==3.5.3`). Serve só para validar a sintaxe; a entrega oficial usa o Apache Hive.

## 6. Consultas analíticas (HiveQL)

| # | Consulta | Pergunta de negócio |
|---|---|---|
| Q01 | `q01_ranking_temas` | Quais temas o público mais assiste e com quais engaja mais? |
| Q02 | `q02_tendencia_mensal` | Como o interesse por tema evolui mês a mês? |
| Q03 | `q03_temas_emergentes` | Quais temas cresceram nos últimos 90 dias? (CTE + `CROSS JOIN` + `datediff`) |
| Q04 | `q04_palavras_comentarios` | Que palavras o público usa nos comentários? (`LATERAL VIEW explode`, `ROW_NUMBER`) |
| Q05 | `q05_intencao_busca_ajuda` | Em que temas o público fala em procurar terapia ou psicólogo? (`RLIKE`) |
| Q06 | `q06_melhor_horario` | Qual dia e horário de publicação rendem mais alcance? (`percentile_approx`) |
| Q07 | `q07_duracao_ideal` | Que duração de vídeo funciona melhor? |
| Q08 | `q08_canais_referencia` | Quais canais são referência em cada tema? (top 5 por partição) |
| Q09 | `q09_tags_relacionadas` | Que assuntos aparecem associados aos temas? |
| Q10 | `q10_indicadores_gerais` | Indicadores gerais (cartões do dashboard) |

## 7. Estrutura do repositório

```
├── docker-compose.yml          # HDFS (namenode/datanode) + Hive (metastore/server) + Postgres
├── docker/hadoop-hive.env      # configuração do Hadoop/Hive
├── pipeline.py                 # orquestrador das etapas
├── src/
│   ├── config.py               # termos de busca, temas, parâmetros
│   ├── coleta_youtube.py       # etapa 1
│   ├── tratamento.py           # etapa 2
│   ├── carga_hdfs.py           # etapa 3
│   ├── executar_hive.py        # etapa 4
│   └── gerar_dados_demo.py     # dados fictícios para teste
├── hive/
│   ├── 01_criar_tabelas.hql    # banco + tabelas externas
│   ├── consultas/q01..q10.hql  # consultas analíticas
│   └── dados_auxiliares/stopwords_pt.txt
├── dashboard/app.py            # etapa 5
├── tests/validar_hql_spark.py  # teste opcional das consultas
├── docs/                       # arquitetura e roteiro de reunião com a clínica
├── data/  results/             # gerados localmente, NÃO versionados
```

## 8. Ética, LGPD e termos de uso

- São coletados apenas **dados públicos**, pela **API oficial** do YouTube, respeitando os [Termos de Serviço da API](https://developers.google.com/youtube/terms/api-services-terms-of-service).
- **Nenhum nome ou ID de autor** de comentário é armazenado: o ID do canal é substituído por um hash SHA-256 com sal.
- URLs, e-mails, telefones e @menções são removidos dos textos.
- **Os datasets não são versionados** (`data/` e `results/` estão no `.gitignore`).
- As análises são agregadas (por tema, dia, faixa); nenhum indivíduo é analisado.
- As recomendações para a clínica observam o Código de Ética Profissional do Psicólogo (CFP) quanto à publicidade.

## 9. Problemas comuns

| Sintoma | Solução |
|---|---|
| `hive-server` reinicia ou o beeline não conecta | Espere mais 1 minuto; veja `docker logs hive-metastore` |
| Erro de `\r` ou `^M` nos containers | Arquivos com CRLF: veja a nota da seção 1 |
| `quotaExceeded` na coleta | Cota diária esgotada; rode de novo no dia seguinte |
| `ports are not available` / porta em uso | O Windows reserva faixas de portas; troque a porta do lado esquerdo em `docker-compose.yml` (ex.: `9870:50070`) ou rode `net stop winnat` e `net start winnat` como administrador |
| Dashboard diz que falta `qXX.csv` | Rode `python pipeline.py analisar` |
