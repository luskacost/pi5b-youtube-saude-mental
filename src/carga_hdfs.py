"""Etapa 3 - Armazenamento: envia os TSV tratados para o HDFS (container "namenode").

A pasta data/processed/ do seu PC está montada dentro do container em /dados
(ver docker-compose.yml), então basta chamar "hdfs dfs -put" lá dentro.

Uso:  python src/carga_hdfs.py
"""
import subprocess
import sys

import config

ARQUIVOS = {
    "videos": "videos/videos.tsv",
    "comentarios": "comentarios/comentarios.tsv",
    "stopwords": "stopwords/stopwords.tsv",
}


def hdfs(*args: str) -> str:
    cmd = ["docker", "exec", "namenode", "hdfs", "dfs", *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"Erro em: {' '.join(cmd)}\n{r.stderr.strip()}")
    return r.stdout


def main() -> None:
    for tabela, relativo in ARQUIVOS.items():
        local = config.DIR_PROCESSED / relativo
        if not local.exists():
            sys.exit(f"Arquivo não encontrado: {local}. Rode o tratamento antes.")
        destino = config.HDFS_DIRS[tabela]
        hdfs("-mkdir", "-p", destino)
        hdfs("-put", "-f", f"/dados/{relativo}", f"{destino}/")
        print(f"[HDFS] {relativo:<30} -> {destino}")
    print("\nConteúdo de /pi5b no HDFS:")
    print(hdfs("-du", "-h", config.HDFS_BASE))


if __name__ == "__main__":
    main()
