"""Etapa 2 - Tratamento e organização dos dados coletados.

Lê data/raw/*.jsonl e gera arquivos TSV (separados por TAB, sem cabeçalho) em
data/processed/, no formato exato das tabelas Hive (hive/01_criar_tabelas.hql):

  videos/videos.tsv            -> tabela videos
  comentarios/comentarios.tsv  -> tabela comentarios
  stopwords/stopwords.tsv      -> tabela stopwords

Principais tratamentos:
  * remoção de vídeos duplicados (o mesmo vídeo pode aparecer em vários termos);
  * conversão da duração ISO-8601 (PT1H2M3S) para segundos;
  * conversão do horário UTC para America/Sao_Paulo, com dia da semana e hora;
  * classificação de cada vídeo em um tema de saúde mental (dicionário em config.TEMAS);
  * limpeza de texto: remove TAB/quebras de linha, URLs, e-mails, telefones e @menções (LGPD).

Uso:  python src/tratamento.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

import config

FUSO = ZoneInfo("America/Sao_Paulo")
DIAS = ["1-Seg", "2-Ter", "3-Qua", "4-Qui", "5-Sex", "6-Sab", "7-Dom"]

RE_URL = re.compile(r"https?://\S+|www\.\S+")
RE_EMAIL = re.compile(r"\S+@\S+\.\S+")
RE_MENCAO = re.compile(r"@[\w.\-]+")
RE_TELEFONE = re.compile(r"\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}")
RE_ESPACOS = re.compile(r"\s+")
RE_DURACAO = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
GERAL = "Saúde mental (geral)"
TEMAS_RE = {tema: [re.compile(p) for p in padroes] for tema, padroes in config.TEMAS.items()}


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def limpar_texto(texto: str, max_chars: int | None = None) -> str:
    texto = texto or ""
    texto = RE_URL.sub(" ", texto)
    texto = RE_EMAIL.sub(" ", texto)
    texto = RE_MENCAO.sub(" ", texto)
    texto = RE_TELEFONE.sub(" ", texto)
    texto = RE_ESPACOS.sub(" ", texto).strip()   # também elimina TAB e quebras de linha
    return texto[:max_chars] if max_chars else texto


def duracao_segundos(iso: str) -> int:
    m = RE_DURACAO.fullmatch(iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def para_local(iso_utc: str) -> datetime:
    return datetime.fromisoformat(iso_utc.replace("Z", "+00:00")).astimezone(FUSO)


def classificar_tema(titulo: str, tags: list[str], descricao: str, termo: str) -> str:
    """Pontua cada tema pela PRESENÇA de cada palavra-chave: título vale 4, tags 2, início da descrição 1.
    Empate -> tema do termo buscado; depois, tema específico antes de "Saúde mental (geral)"."""
    campos = [(4, sem_acento(titulo.lower())),
              (2, sem_acento(" ".join(tags).lower())),
              (1, sem_acento((descricao or "")[:300].lower()))]
    pontos = Counter()
    for tema, padroes in TEMAS_RE.items():
        for p in padroes:
            pontos[tema] += sum(peso for peso, texto in campos if p.search(texto))
    tema_padrao = config.TERMOS_BUSCA.get(termo, GERAL)
    if max(pontos.values(), default=0) == 0:
        return tema_padrao
    melhor = max(pontos.values())
    empatados = [t for t, v in pontos.items() if v == melhor]
    if tema_padrao in empatados:          # 1º critério de desempate: tema do termo buscado
        return tema_padrao
    especificos = [t for t in empatados if t != GERAL]
    return especificos[0] if especificos else GERAL   # 2º: tema específico antes do geral


def em_espanhol(snippet: dict) -> bool:
    """A busca usa relevanceLanguage=pt, mas a API ainda devolve alguns vídeos em espanhol."""
    idiomas = (snippet.get("defaultAudioLanguage", ""), snippet.get("defaultLanguage", ""))
    return any(i.lower().startswith("es") for i in idiomas)


def ler_jsonl(caminho):
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def gravar_tsv(caminho, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        for linha in linhas:
            campos = ["" if v is None else RE_ESPACOS.sub(" ", str(v)) for v in linha]
            f.write("\t".join(campos) + "\n")


def main() -> None:
    videos_raw = ler_jsonl(config.DIR_RAW / "videos.jsonl")
    comentarios_raw = ler_jsonl(config.DIR_RAW / "comentarios.jsonl")
    if not videos_raw:
        raise SystemExit("Nenhum vídeo em data/raw/videos.jsonl. Rode a coleta (ou a demo) antes.")

    linhas_videos, vistos, descartados_idioma = [], set(), 0
    for v in videos_raw:
        sn, st, cd = v.get("snippet", {}), v.get("statistics", {}), v.get("contentDetails", {})
        if v["id"] in vistos:
            continue
        if em_espanhol(sn):
            descartados_idioma += 1
            continue
        vistos.add(v["id"])
        dt = para_local(sn["publishedAt"])
        tags = sn.get("tags", []) or []
        linhas_videos.append([
            v["id"],
            limpar_texto(sn.get("title", ""), 300),
            sn.get("channelId", ""),
            limpar_texto(sn.get("channelTitle", ""), 150),
            dt.strftime("%Y-%m-%d %H:%M:%S"),
            dt.strftime("%Y-%m"),
            DIAS[dt.weekday()],
            dt.hour,
            duracao_segundos(cd.get("duration", "")),
            int(st.get("viewCount", 0) or 0),
            int(st.get("likeCount", 0) or 0),
            int(st.get("commentCount", 0) or 0),
            classificar_tema(sn.get("title", ""), tags, sn.get("description", ""), v.get("termo_busca", "")),
            v.get("termo_busca", ""),
            limpar_texto("|".join(tags), 1000),
        ])

    linhas_coment, vistos_c = [], set()
    for c in comentarios_raw:
        if c["id"] in vistos_c or c["video_id"] not in vistos:
            continue
        vistos_c.add(c["id"])
        texto = limpar_texto(c.get("texto", ""), 2000)
        if not texto:
            continue
        dt = para_local(c["publicado_em"]) if c.get("publicado_em") else None
        linhas_coment.append([
            c["id"], c["video_id"], c["autor_hash"], texto, int(c.get("likes", 0) or 0),
            dt.strftime("%Y-%m-%d %H:%M:%S") if dt else "",
        ])

    # stopwords com e sem acento (os comentários podem vir de qualquer forma)
    with open(config.ARQ_STOPWORDS, encoding="utf-8") as f:
        base = [l.strip().lower() for l in f if l.strip() and not l.startswith("#")]
    stopwords = sorted(set(base) | {sem_acento(p) for p in base})

    gravar_tsv(config.DIR_PROCESSED / "videos" / "videos.tsv", linhas_videos)
    gravar_tsv(config.DIR_PROCESSED / "comentarios" / "comentarios.tsv", linhas_coment)
    gravar_tsv(config.DIR_PROCESSED / "stopwords" / "stopwords.tsv", [[s] for s in stopwords])

    fonte = "demo" if any("[DEMO]" in l[1] for l in linhas_videos[:20]) else "youtube"
    (config.DIR_PROCESSED / "_FONTE.txt").write_text(fonte, encoding="utf-8")

    temas = Counter(l[12] for l in linhas_videos)
    print(f"Vídeos únicos: {len(linhas_videos)} | Comentários: {len(linhas_coment)} | Fonte: {fonte}"
          f" | Descartados (espanhol): {descartados_idioma}")
    for tema, n in temas.most_common():
        print(f"  {tema:<28} {n}")


if __name__ == "__main__":
    main()
