"""Teste local (opcional) das consultas HiveQL sem Docker, usando Spark SQL com suporte a Hive.

Útil para checar a sintaxe e os resultados antes de subir o cluster. Copia os TSV de
data/processed/ para uma pasta temporária, cria as mesmas tabelas externas e roda
cada hive/consultas/q*.hql, salvando em results/ (mesmo formato do executar_hive.py).

A entrega oficial do PI usa o Apache Hive (src/executar_hive.py); este script é só apoio.

Requisitos: Java 8+ e  pip install pyspark==3.5.3
Uso:        python tests/validar_hql_spark.py
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import config  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402


def comandos(sql: str) -> list[str]:
    sql = re.sub(r"--[^\n]*", "", sql)
    return [c.strip() for c in sql.split(";") if c.strip()]


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="pi5b_"))
    for tabela in ("videos", "comentarios", "stopwords"):
        shutil.copytree(config.DIR_PROCESSED / tabela, tmp / tabela)

    spark = (SparkSession.builder.master("local[*]").appName("pi5b-teste")
             .config("spark.sql.warehouse.dir", str(tmp / "warehouse"))
             .config("spark.ui.enabled", "false")
             .enableHiveSupport().getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    ddl = (config.DIR_HIVE / "01_criar_tabelas.hql").read_text(encoding="utf-8")
    ddl = ddl.replace("LOCATION '/pi5b/", f"LOCATION 'file://{tmp.as_posix()}/")
    for cmd in comandos(ddl):
        df = spark.sql(cmd)
    df.show()

    config.DIR_RESULTS.mkdir(exist_ok=True)
    for arq in sorted((config.DIR_HIVE / "consultas").glob("q*.hql")):
        df = None
        for cmd in comandos(arq.read_text(encoding="utf-8")):
            df = spark.sql(cmd)
        pdf = df.toPandas()
        pdf.to_csv(config.DIR_RESULTS / arq.with_suffix(".csv").name, index=False)
        print(f"[OK] {arq.name:<32} {len(pdf):>5} linhas")

    fonte = config.DIR_PROCESSED / "_FONTE.txt"
    if fonte.exists():
        shutil.copy(fonte, config.DIR_RESULTS / "_FONTE.txt")
    spark.stop()


if __name__ == "__main__":
    main()
