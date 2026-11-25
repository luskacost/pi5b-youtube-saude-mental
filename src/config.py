"""Configurações centrais do projeto: caminhos, termos de busca e dicionário de temas.

Para ajustar o escopo da coleta, edite TERMOS_BUSCA e TEMAS aqui.
"""
from pathlib import Path

# ---------------------------------------------------------------- caminhos
RAIZ = Path(__file__).resolve().parent.parent
DIR_RAW = RAIZ / "data" / "raw"
DIR_PROCESSED = RAIZ / "data" / "processed"
DIR_RESULTS = RAIZ / "results"
DIR_HIVE = RAIZ / "hive"
ARQ_STOPWORDS = DIR_HIVE / "dados_auxiliares" / "stopwords_pt.txt"

# Caminhos dentro do HDFS (precisam bater com o LOCATION das tabelas em hive/01_criar_tabelas.hql)
HDFS_BASE = "/pi5b"
HDFS_DIRS = {
    "videos": f"{HDFS_BASE}/videos",
    "comentarios": f"{HDFS_BASE}/comentarios",
    "stopwords": f"{HDFS_BASE}/stopwords",
}

# ---------------------------------------------------------------- coleta
# Parâmetros da YouTube Data API v3 (cota gratuita: 10.000 unidades/dia).
# Custo aproximado com os valores abaixo: 14 termos x 2 páginas x 100 = 2.800 (busca)
# + ~30 (detalhes dos vídeos) + ~1.400 (comentários) ≈ 4.300 unidades.
DIAS_RETROATIVOS = 365        # janela de publicação analisada
PAGINAS_POR_TERMO = 2         # cada página = até 50 vídeos = 100 unidades de cota
COMENTARIOS_POR_VIDEO = 100   # 1 página de commentThreads = 1 unidade de cota
REGIAO = "BR"
IDIOMA = "pt"

# Termos pesquisados no YouTube -> tema "padrão" caso o classificador não encontre outro.
TERMOS_BUSCA = {
    "ansiedade": "Ansiedade",
    "crise de pânico": "Ansiedade",
    "depressão": "Depressão",
    "burnout trabalho": "Burnout e estresse",
    "TDAH adulto": "TDAH",
    "autismo adulto": "Autismo (TEA)",
    "autoestima": "Autoestima",
    "dependência emocional": "Relacionamentos",
    "relacionamento abusivo": "Relacionamentos",
    "luto como lidar": "Luto",
    "terapia psicológica": "Psicoterapia",
    "saúde mental": "Saúde mental (geral)",
    "psicologia infantil": "Infância e parentalidade",
    "insônia": "Sono",
}

# Classificador por palavras-chave (expressões regulares, sem acento e minúsculas).
# O vídeo recebe o tema com mais ocorrências em título + tags + descrição.
TEMAS = {
    "Ansiedade": [r"ansiedad", r"ansios", r"panico", r"crise de panico", r"fobia"],
    "Depressão": [r"depress", r"tristeza profunda", r"desanimo"],
    "Burnout e estresse": [r"burnout", r"estresse", r"stress", r"esgotamento"],
    "TDAH": [r"tdah", r"deficit de atencao", r"hiperativ"],
    "Autismo (TEA)": [r"autis", r"\btea\b", r"espectro autista", r"asperger"],
    "Autoestima": [r"autoestima", r"auto estima", r"amor proprio", r"inseguranc"],
    "Relacionamentos": [r"relacionamento", r"dependencia emocional", r"abusiv", r"narcisis", r"ciume", r"casal"],
    "Luto": [r"\bluto\b", r"perda de alguem", r"morte de"],
    "Psicoterapia": [r"terapia", r"psicoterap", r"psicolog[oa]", r"\btcc\b", r"cognitivo comportamental", r"psicanalis"],
    "Infância e parentalidade": [r"infantil", r"crianca", r"filhos", r"parentalidade", r"adolescen"],
    "Sono": [r"insonia", r"\bsono\b", r"dormir"],
    "Saúde mental (geral)": [r"saude mental", r"bem estar", r"adoecimento mental", r"sofrimento psiquico"],
}

# Expressão regular (HiveQL e Python) que marca comentário com intenção de buscar ajuda profissional.
REGEX_BUSCA_AJUDA = (
    r"(psicolog|terapia|terapeuta|psiquiatr|ajuda profissional|tratamento|consulta|"
    r"preciso de ajuda|procurar ajuda|fazer terapia|acompanhamento)"
)
