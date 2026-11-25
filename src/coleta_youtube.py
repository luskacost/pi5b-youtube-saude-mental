"""Etapa 1 - Coleta de dados públicos do YouTube (YouTube Data API v3).

Coleta, para cada termo de busca definido em config.TERMOS_BUSCA:
  * vídeos publicados no Brasil, em português, nos últimos DIAS_RETROATIVOS dias;
  * estatísticas (views, likes, comentários), duração e tags de cada vídeo;
  * os comentários públicos mais relevantes de cada vídeo.

LGPD: o nome e o ID do autor de cada comentário NÃO são gravados. O ID do canal do
autor é substituído por um hash SHA-256 com "sal" (SALT_ANONIMIZACAO no .env), o que
permite contar autores distintos sem identificar ninguém.

Saída: data/raw/videos.jsonl e data/raw/comentarios.jsonl (uma linha JSON por registro).
A coleta é retomável: vídeos já coletados são pulados se o script for rodado de novo.

Uso:  python src/coleta_youtube.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config

ARQ_VIDEOS = config.DIR_RAW / "videos.jsonl"
ARQ_COMENTARIOS = config.DIR_RAW / "comentarios.jsonl"


def anonimizar(valor: str, sal: str) -> str:
    return hashlib.sha256((sal + valor).encode("utf-8")).hexdigest()[:16]


def ids_ja_coletados(arquivo) -> set[str]:
    if not arquivo.exists():
        return set()
    with open(arquivo, encoding="utf-8") as f:
        return {json.loads(linha)["id"] for linha in f if linha.strip()}


def buscar_ids(youtube, termo: str, publicado_apos: str) -> list[str]:
    ids, token = [], None
    for _ in range(config.PAGINAS_POR_TERMO):
        resp = youtube.search().list(
            q=termo, part="id", type="video", maxResults=50,
            regionCode=config.REGIAO, relevanceLanguage=config.IDIOMA,
            publishedAfter=publicado_apos, order="relevance", pageToken=token,
        ).execute()
        ids += [item["id"]["videoId"] for item in resp.get("items", [])]
        token = resp.get("nextPageToken")
        if not token:
            break
    return ids


def detalhes_videos(youtube, ids: list[str]) -> list[dict]:
    videos = []
    for i in range(0, len(ids), 50):
        resp = youtube.videos().list(
            id=",".join(ids[i:i + 50]), part="snippet,statistics,contentDetails"
        ).execute()
        videos += resp.get("items", [])
    return videos


def comentarios_video(youtube, video_id: str, sal: str) -> list[dict]:
    try:
        resp = youtube.commentThreads().list(
            videoId=video_id, part="snippet", maxResults=config.COMENTARIOS_POR_VIDEO,
            order="relevance", textFormat="plainText",
        ).execute()
    except HttpError as e:
        if e.resp.status in (403, 404):   # comentários desativados ou vídeo indisponível
            return []
        raise
    saida = []
    for item in resp.get("items", []):
        c = item["snippet"]["topLevelComment"]["snippet"]
        autor = (c.get("authorChannelId") or {}).get("value", "") or c.get("authorDisplayName", "")
        saida.append({
            "id": item["id"],
            "video_id": video_id,
            "autor_hash": anonimizar(autor, sal),
            "texto": c.get("textDisplay", ""),
            "likes": c.get("likeCount", 0),
            "publicado_em": c.get("publishedAt"),
        })
    return saida


def main() -> None:
    load_dotenv(config.RAIZ / ".env")
    chave = os.getenv("YOUTUBE_API_KEY")
    sal = os.getenv("SALT_ANONIMIZACAO", "")
    if not chave or chave.startswith("cole_"):
        sys.exit("Defina YOUTUBE_API_KEY no arquivo .env (veja o README).")
    if not sal or sal.startswith("troque"):
        sys.exit("Defina SALT_ANONIMIZACAO no arquivo .env (qualquer frase longa).")

    config.DIR_RAW.mkdir(parents=True, exist_ok=True)
    youtube = build("youtube", "v3", developerKey=chave, cache_discovery=False)
    publicado_apos = (datetime.now(timezone.utc) - timedelta(days=config.DIAS_RETROATIVOS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ja_videos = ids_ja_coletados(ARQ_VIDEOS)
    ja_coment_videos = set()
    if ARQ_COMENTARIOS.exists():
        with open(ARQ_COMENTARIOS, encoding="utf-8") as f:
            ja_coment_videos = {json.loads(l)["video_id"] for l in f if l.strip()}

    try:
        # Fase 1: vídeos de cada termo de busca
        for termo in config.TERMOS_BUSCA:
            print(f"[busca] '{termo}'")
            ids = [i for i in buscar_ids(youtube, termo, publicado_apos) if i not in ja_videos]
            novos = detalhes_videos(youtube, ids)
            with open(ARQ_VIDEOS, "a", encoding="utf-8") as f:
                for v in novos:
                    v["termo_busca"] = termo
                    v["coletado_em"] = datetime.now(timezone.utc).isoformat()
                    f.write(json.dumps(v, ensure_ascii=False) + "\n")
                    ja_videos.add(v["id"])
            print(f"         {len(novos)} vídeos novos")

        # Fase 2: comentários de todos os vídeos que ainda não têm comentários coletados
        with open(ARQ_VIDEOS, encoding="utf-8") as f:
            pendentes = [json.loads(l) for l in f if l.strip()]
        pendentes = [v for v in pendentes if v["id"] not in ja_coment_videos
                     and int(v.get("statistics", {}).get("commentCount", 0) or 0) > 0]
        print(f"\n[comentários] {len(pendentes)} vídeos para processar")
        n_com = 0
        with open(ARQ_COMENTARIOS, "a", encoding="utf-8") as f:
            for k, v in enumerate(pendentes, 1):
                for c in comentarios_video(youtube, v["id"], sal):
                    f.write(json.dumps(c, ensure_ascii=False) + "\n")
                    n_com += 1
                ja_coment_videos.add(v["id"])
                if k % 100 == 0:
                    print(f"         {k}/{len(pendentes)} vídeos, {n_com} comentários")
        print(f"         {n_com} comentários novos")
    except HttpError as e:
        if "quotaExceeded" in str(e):
            print("\nCota diária da API esgotada. Os dados já coletados foram salvos;"
                  " rode o script de novo amanhã para continuar de onde parou.")
        else:
            raise

    print(f"\nTotal de vídeos em {ARQ_VIDEOS.name}: {len(ja_videos)}")


if __name__ == "__main__":
    main()
