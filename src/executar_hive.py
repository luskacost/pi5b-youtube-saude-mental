"""Etapa 4 - Análise: cria as tabelas no Hive e executa as consultas HiveQL.

Cada arquivo hive/consultas/qXX_*.hql é executado no HiveServer2 (container
"hive-server") via beeline, e o resultado é salvo em results/qXX_*.csv, que o
dashboard lê.

Uso:
  python src/executar_hive.py              # cria tabelas + roda todas as consultas
  python src/executar_hive.py q03 q05      # roda só as consultas indicadas
"""
import shutil
import subprocess
import sys
import time

import config

BEELINE = ["docker", "exec", "hive-server", "beeline", "-u", "jdbc:hive2://localhost:10000",
           "-n", "root", "--silent=true", "--showHeader=true", "--outputformat=csv2"]
RUIDO = ("SLF4J", "No rows", "Connecting", "Connected", "Driver:", "Transaction", "Beeline version",
         "Closing", "0: jdbc", "WARN", "INFO")


def beeline_arquivo(caminho_container: str) -> str:
    r = subprocess.run(BEELINE + ["-f", caminho_container], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"Falha ao executar {caminho_container}:\n{r.stderr[-2000:]}")
    linhas = [l for l in r.stdout.splitlines() if l.strip() and not l.startswith(RUIDO)]
    return "\n".join(linhas) + "\n"


def main(filtro: list[str]) -> None:
    config.DIR_RESULTS.mkdir(exist_ok=True)
    if not filtro:
        print("[Hive] criando banco e tabelas externas...")
        print(beeline_arquivo("/hive-scripts/01_criar_tabelas.hql"))

    consultas = sorted((config.DIR_HIVE / "consultas").glob("q*.hql"))
    if filtro:
        consultas = [c for c in consultas if any(c.name.startswith(f) for f in filtro)]
    for arq in consultas:
        t0 = time.time()
        csv = beeline_arquivo(f"/hive-scripts/consultas/{arq.name}")
        destino = config.DIR_RESULTS / arq.with_suffix(".csv").name
        destino.write_text(csv, encoding="utf-8")
        print(f"[Hive] {arq.name:<32} {csv.count(chr(10)) - 1:>5} linhas  ({time.time() - t0:.0f}s)")

    fonte = config.DIR_PROCESSED / "_FONTE.txt"
    if fonte.exists():
        shutil.copy(fonte, config.DIR_RESULTS / "_FONTE.txt")
    print(f"\nResultados salvos em {config.DIR_RESULTS}")


if __name__ == "__main__":
    main(sys.argv[1:])
