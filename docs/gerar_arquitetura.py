import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(13, 3.6), dpi=200)
ax.set_xlim(0, 13.5); ax.set_ylim(0, 3.6); ax.axis("off")
etapas = [
 ("1. Coleta", "YouTube Data API v3\n(Python)", "#eaf2fc"),
 ("2. Tratamento", "Python: limpeza, LGPD,\nclassificação de temas", "#eaf2fc"),
 ("3. Armazenamento", "Hadoop HDFS\n(/pi5b)", "#d6e6fa"),
 ("4. Análise", "Apache Hive\n10 consultas HiveQL", "#d6e6fa"),
 ("5. Visualização", "Streamlit + Plotly\nDashboard analítico", "#eaf2fc"),
]
w, gap, y = 2.2, 0.45, 1.0
for i, (t, s, c) in enumerate(etapas):
    x = 0.2 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, y), w, 1.7, boxstyle="round,pad=0.02,rounding_size=0.12", fc=c, ec="#257de0", lw=1.5))
    ax.text(x + w/2, y + 1.25, t, ha="center", va="center", fontsize=12, weight="bold", color="#191919")
    ax.text(x + w/2, y + 0.6, s, ha="center", va="center", fontsize=9.5, color="#333333")
    if i < len(etapas) - 1:
        ax.annotate("", xy=(x + w + gap - 0.03, y + 0.85), xytext=(x + w + 0.03, y + 0.85),
                    arrowprops=dict(arrowstyle="-|>", color="#666666", lw=1.6))
ax.add_patch(FancyBboxPatch((5.5, 0.15), 4.85, 0.55, boxstyle="round,pad=0.02,rounding_size=0.1", fc="none", ec="#999999", ls="--"))
ax.text(7.92, 0.42, "Ambiente Docker (HDFS + Hive + PostgreSQL)", ha="center", fontsize=9, color="#555555")
ax.text(0.2, 3.35, "Arquitetura da solução", fontsize=13, weight="bold", color="#191919")
ax.text(13.3, 0.42, "Decisão: Érica Clínica", ha="right", fontsize=9, color="#555555", style="italic")
plt.savefig("docs/arquitetura.png", bbox_inches="tight", facecolor="white")
