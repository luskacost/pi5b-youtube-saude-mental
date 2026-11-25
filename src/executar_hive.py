"""Etapa 4 - Análise: cria as tabelas no Hive e executa as consultas HiveQL.

Cada arquivo hive/consultas/qXX_*.hql é executado no HiveServer2 (container
"hive-server") via beeline, e o resultado é salvo em results/qXX_*.csv, que o
dashboard lê.

Uso:
  python src/executar_hive.py              # cria tabelas + roda todas as consultas
  python src/executar_hive.py q03 q05      # roda só as consultas indicadas
"""
import re
import shutil
import subprocess
import sys
import time

import config

# HADOOP_CLIENT_OPTS: força UTF-8 no cliente Java (senão acentos viram "?", inclusive nas regex
# das consultas) e faz o csv2 usar aspas normais em vez do caractere nulo (\0).
JAVA_OPTS = "-Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Ddisable.quoting.for.sv=false"
BEELINE = ["docker", "exec", "-e", f"HADOOP_CLIENT_OPTS={JAVA_OPTS}", "-e", "LANG=C.UTF-8",
           "hive-server", "beeline", "-u", "jdbc:hive2://localhost:10000",
           "-n", "root", "--silent=true", "--showHeader=true", "--outputformat=csv2",
           "--hiveconf", "hive.resultset.use.unique.column.names=false"]   # sem prefixo "tabela." nas colunas
RUIDO = ("SLF4J", "No rows", "Connecting", "Connected", "Driver:", "Transaction", "Beeline version",
         "Closing", "0: jdbc", "WARN", "INFO")


def beeline_arquivo(caminho_container: str) -> str:
    r = subprocess.run(BEELINE + ["-f", caminho_container], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"Falha ao executar {caminho_container}:\n{r.stderr[-2000:]}")
    return limpar_saida(r.stdout)


def limpar_saida(texto: str) -> str:
    """O beeline (Hive 2.3) escreve "null" para cada linha de comentário/SET do script e pode
    prefixar as colunas com o alias da tabela (ex.: "v.qtd_videos"). Aqui sobra só o CSV."""
    linhas = []
    texto = texto.replace("\x00", '"')
    for l in texto.splitlines():
        l = re.sub(r"^(null)+", "", l.rstrip())
        if l.strip() and not l.startswith(RUIDO):
            linhas.append(l)
    if linhas:
        linhas[0] = ",".join(re.sub(r"^\w+\.", "", c) for c in linhas[0].split(","))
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
        if any(x in csv for x in ("Depress?o", "Inf?ncia", "Sa?de")):
            sys.exit("Os acentos saíram como '?' (beeline sem UTF-8). Veja 'Problemas comuns' no README.")
        destino.write_text(csv, encoding="utf-8")
        print(f"[Hive] {arq.name:<32} {csv.count(chr(10)) - 1:>5} linhas  ({time.time() - t0:.0f}s)")

    fonte = config.DIR_PROCESSED / "_FONTE.txt"
    if fonte.exists():
        shutil.copy(fonte, config.DIR_RESULTS / "_FONTE.txt")
    print(f"\nResultados salvos em {config.DIR_RESULTS}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--limpar"]:          # corrige CSVs já gerados, sem rodar o Hive de novo
        for arq in sorted(config.DIR_RESULTS.glob("q*.csv")):
            arq.write_text(limpar_saida(arq.read_text(encoding="utf-8")), encoding="utf-8")
            print(f"[limpo] {arq.name}")
    else:
        main(sys.argv[1:])
