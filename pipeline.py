"""Orquestrador do pipeline do PI V-B. Rode da raiz do projeto.

  python pipeline.py coletar     # 1. YouTube Data API  -> data/raw/
  python pipeline.py demo        # 1'. dados FICTÍCIOS  -> data/raw/ (só para teste)
  python pipeline.py tratar      # 2. limpeza/temas     -> data/processed/
  python pipeline.py carregar    # 3. data/processed/   -> HDFS (/pi5b)
  python pipeline.py analisar    # 4. Hive (DDL + q01..q10) -> results/
  python pipeline.py dashboard   # 5. abre o Streamlit
  python pipeline.py tudo        # 2 + 3 + 4 (depois de coletar)
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PY = sys.executable
ETAPAS = {
    "coletar": [[PY, "src/coleta_youtube.py"]],
    "demo": [[PY, "src/gerar_dados_demo.py"]],
    "tratar": [[PY, "src/tratamento.py"]],
    "carregar": [[PY, "src/carga_hdfs.py"]],
    "analisar": [[PY, "src/executar_hive.py"]],
    "dashboard": [[PY, "-m", "streamlit", "run", "dashboard/app.py"]],
}
ETAPAS["tudo"] = ETAPAS["tratar"] + ETAPAS["carregar"] + ETAPAS["analisar"]

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ETAPAS:
        sys.exit(__doc__)
    for cmd in ETAPAS[sys.argv[1]]:
        print(f"\n>>> {' '.join(cmd[1:])}")
        if subprocess.run(cmd, cwd=RAIZ).returncode != 0:
            sys.exit(1)
