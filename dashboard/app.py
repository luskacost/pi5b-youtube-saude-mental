"""Dashboard analítico do PI V-B - Inteligência de mercado em saúde mental (YouTube).

Lê os CSV gerados pelas consultas HiveQL (results/qXX_*.csv).
Uso:  streamlit run dashboard/app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RESULTS = Path(__file__).resolve().parent.parent / "results"

# Paleta (validada para daltonismo): uma cor por função, nunca arco-íris.
AZUL, LARANJA, VERDE_AGUA = "#257de0", "#f47230", "#00b894"
CINZA, TEXTO, TEXTO_2 = "#c9c9c9", "#191919", "#666666"
SEQUENCIAL = ["#eaf2fc", "#b9d4f5", "#7fb0ec", "#4a8fe3", "#257de0", "#185aa6"]
SERIES = [AZUL, LARANJA, VERDE_AGUA]   # máximo de 3 temas comparados ao mesmo tempo

st.set_page_config(page_title="Saúde mental no YouTube | Érica Clínica", page_icon="🧠", layout="wide")


@st.cache_data
def ler(nome: str) -> pd.DataFrame:
    arq = next(RESULTS.glob(f"{nome}*.csv"), None)
    if arq is None:
        st.error(f"Arquivo {nome}*.csv não encontrado em results/. Rode `python pipeline.py analisar`.")
        st.stop()
    return pd.read_csv(arq)


def estilo(fig, altura=380):
    fig.update_layout(
        template="simple_white", height=altura, margin=dict(l=10, r=10, t=30, b=10),
        font=dict(color=TEXTO, size=13), hoverlabel=dict(bgcolor="white"),
        legend=dict(orientation="h", y=1.08, x=0, title=None),
    )
    fig.update_xaxes(showgrid=False, linecolor=CINZA, title_font_color=TEXTO_2)
    fig.update_yaxes(showgrid=True, gridcolor="#eeeeee", linecolor=CINZA, title_font_color=TEXTO_2)
    return fig


def barras_h(df, x, y, titulo_x, fmt, destaque=None):
    df = df.sort_values(x)
    cores = [AZUL if (destaque is None or v in destaque) else CINZA for v in df[y]]
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y], orientation="h", marker=dict(color=cores, cornerradius=4),
        text=df[x].map(fmt), textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>" + titulo_x + ": %{text}<extra></extra>",
    ))
    fig.update_xaxes(title=titulo_x, showticklabels=False)
    return estilo(fig, 34 * len(df) + 80)


def num(v):
    v = float(v)
    for lim, suf in ((1e9, " bi"), (1e6, " mi"), (1e3, " mil")):
        if abs(v) >= lim:
            return f"{v / lim:,.1f}{suf}".replace(".", ",")
    return f"{v:,.0f}".replace(",", ".")


def pct(v):
    return f"{v:,.1f}%".replace(".", ",")


# ------------------------------------------------------------------ dados
kpi = ler("q10").iloc[0]
temas = ler("q01")
mensal = ler("q02")
emerg = ler("q03")
palavras = ler("q04")
ajuda = ler("q05")
horario = ler("q06")
duracao = ler("q07")
canais = ler("q08")
tags = ler("q09")

fonte = (RESULTS / "_FONTE.txt").read_text().strip() if (RESULTS / "_FONTE.txt").exists() else "youtube"
if fonte == "demo":
    st.error("⚠️ DADOS FICTÍCIOS DE DEMONSTRAÇÃO - não use estes números no relatório nem com a clínica. "
             "Rode a coleta real (`python pipeline.py coletar`) e o pipeline de novo.")

# ------------------------------------------------------------------ cabeçalho
st.title("🧠 Saúde mental no YouTube")
st.caption(f"Inteligência de mercado para a **Érica Clínica Multidisciplinar** · vídeos publicados entre "
           f"{pd.to_datetime(kpi.data_inicial):%d/%m/%Y} e {pd.to_datetime(kpi.data_final):%d/%m/%Y} · "
           "Fonte: YouTube Data API v3 · Processamento: Hadoop HDFS + Apache Hive")

c = st.columns(5)
c[0].metric("Vídeos analisados", num(kpi.qtd_videos))
c[1].metric("Canais", num(kpi.qtd_canais))
c[2].metric("Visualizações somadas", num(kpi.total_views))
c[3].metric("Comentários analisados", num(kpi.qtd_comentarios))
c[4].metric("Engajamento médio", pct(kpi.taxa_engajamento_pct), help="(curtidas + comentários) ÷ visualizações")

aba = st.tabs(["📊 Temas em alta", "📈 Tendências", "💬 O que o público diz", "🎬 Estratégia de conteúdo",
               "✅ Recomendações", "🗂️ Tabelas"])

# ------------------------------------------------------------------ 1. temas
with aba[0]:
    st.subheader("Quais temas o público mais assiste?")
    metrica = st.radio("Ordenar por", ["Mediana de views por vídeo", "Visualizações totais", "Engajamento"],
                       horizontal=True)
    col, fmt = {"Visualizações totais": ("total_views", num),
                "Mediana de views por vídeo": ("mediana_views", num),
                "Engajamento": ("taxa_engajamento_pct", pct)}[metrica]
    top3 = temas.nlargest(3, col)["tema"].tolist()
    st.plotly_chart(barras_h(temas, col, "tema", metrica, fmt, destaque=top3), width="stretch")
    st.caption("Em azul, os 3 primeiros. A **mediana** mostra o desempenho típico de um vídeo do tema; "
               "o **total** pode ser puxado por poucos vídeos virais (compare as duas opções).")

# ------------------------------------------------------------------ 2. tendências
with aba[1]:
    st.subheader("Temas emergentes: últimos 90 dias × 9 meses anteriores")
    e = emerg.sort_values("variacao_participacao_pp")
    fig = go.Figure(go.Bar(
        x=e.variacao_participacao_pp, y=e.tema, orientation="h",
        marker=dict(color=[AZUL if v >= 0 else LARANJA for v in e.variacao_participacao_pp], cornerradius=4),
        text=e.variacao_participacao_pp.map(lambda v: f"{v:+.1f} p.p.".replace(".", ",")),
        textposition="outside", cliponaxis=False,
        customdata=e[["participacao_anterior_pct", "participacao_recente_pct",
                      "mediana_views_dia_anteriores", "mediana_views_dia_recentes"]],
        hovertemplate="%{y}<br>Participação: %{customdata[0]}% → %{customdata[1]}%"
                      "<br>Mediana de views/dia: %{customdata[2]} → %{customdata[3]}<extra></extra>",
    ))
    fig.add_vline(x=0, line_color=TEXTO_2, line_width=1)
    fig.update_xaxes(title="Variação da participação do tema entre os vídeos publicados (pontos percentuais)")
    st.plotly_chart(estilo(fig, 34 * len(e) + 80), width="stretch")
    st.caption("Azul = o tema ocupa uma fatia maior das publicações recentes; laranja = fatia menor. "
               "Usamos participação (e não contagem) porque a busca do YouTube favorece vídeos novos. "
               "Passe o mouse para ver a velocidade de audiência (mediana de views por dia).")

    st.subheader("Evolução mensal das visualizações")
    escolha = st.multiselect("Compare até 3 temas", temas["tema"].tolist(), default=temas["tema"].head(3).tolist(),
                             max_selections=3)
    m = mensal[mensal.tema.isin(escolha)]
    fig = px.line(m, x="ano_mes", y="total_views", color="tema", markers=True,
                  color_discrete_map={t: SERIES[i] for i, t in enumerate(escolha)},
                  labels={"ano_mes": "Mês de publicação", "total_views": "Visualizações", "tema": "Tema"})
    fig.update_traces(line_width=2, marker_size=8)
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(estilo(fig), width="stretch")

# ------------------------------------------------------------------ 3. público
with aba[2]:
    st.subheader("Em quais temas o público fala em buscar ajuda profissional?")
    st.plotly_chart(barras_h(ajuda, "pct_busca_ajuda", "tema", "% dos comentários", pct,
                             destaque=ajuda.nlargest(3, "pct_busca_ajuda")["tema"].tolist()),
                    width="stretch")
    st.caption("Comentários que citam psicólogo, terapia, psiquiatra, tratamento, consulta ou pedem ajuda.")

    st.subheader("Palavras mais usadas nos comentários")
    tema_sel = st.selectbox("Tema", sorted(palavras.tema.unique()))
    p = palavras[palavras.tema == tema_sel].rename(columns={"frequencia": "Ocorrências"})
    st.plotly_chart(barras_h(p, "Ocorrências", "palavra", "Ocorrências", num), width="stretch")

# ------------------------------------------------------------------ 4. estratégia
with aba[3]:
    st.subheader("Quando publicar? Mediana de visualizações por dia e horário")
    h = horario.pivot(index="faixa_horaria", columns="dia_semana", values="mediana_views")
    h.index = [i.split("-", 1)[1] for i in h.index]
    h.columns = [c.split("-", 1)[1] for c in h.columns]
    fig = px.imshow(h, color_continuous_scale=SEQUENCIAL, text_auto=".3s", aspect="auto",
                    labels=dict(x="Dia", y="Faixa horária", color="Mediana de views"))
    fig.update_traces(xgap=2, ygap=2)
    st.plotly_chart(estilo(fig, 320), width="stretch")
    st.caption("Horário de Brasília. Quanto mais escuro, mais visualizações um vídeo típico recebe.")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Qual duração funciona melhor?")
        d = duracao.assign(faixa=duracao.faixa_duracao.str.split("-", n=1).str[1])
        fig = go.Figure(go.Bar(x=d.faixa, y=d.mediana_views, marker=dict(color=AZUL, cornerradius=4),
                               text=d.mediana_views.map(num), textposition="outside", cliponaxis=False,
                               customdata=d[["qtd_videos", "taxa_engajamento_pct"]],
                               hovertemplate="%{x}<br>Mediana: %{text}<br>Vídeos: %{customdata[0]}"
                                             "<br>Engajamento: %{customdata[1]}%<extra></extra>"))
        fig.update_yaxes(title="Mediana de visualizações")
        st.plotly_chart(estilo(fig), width="stretch")
    with col2:
        st.subheader("Assuntos relacionados (tags)")
        t = tags.head(15)
        st.plotly_chart(barras_h(t, "qtd_videos", "tag", "Vídeos com a tag", num), width="stretch")

    st.subheader("Canais de referência por tema")
    tema_c = st.selectbox("Tema ", sorted(canais.tema.unique()))
    st.dataframe(canais[canais.tema == tema_c].drop(columns="tema").rename(columns={
        "posicao": "#", "canal_titulo": "Canal", "qtd_videos": "Vídeos", "total_views": "Visualizações",
        "taxa_engajamento_pct": "Engajamento (%)"}), hide_index=True, width="stretch")

# ------------------------------------------------------------------ 5. recomendações
with aba[4]:
    st.subheader("Recomendações geradas a partir dos dados")
    t_views = temas.nlargest(3, "mediana_views")["tema"].tolist()
    t_emerg = emerg.nlargest(3, "variacao_participacao_pp")
    # "Psicoterapia" fica de fora: vídeos sobre terapia naturalmente geram comentários sobre terapia
    t_ajuda = ajuda[ajuda.tema != "Psicoterapia"].nlargest(3, "pct_busca_ajuda")["tema"].tolist()
    melhor_h = horario[horario.qtd_videos >= 20].nlargest(1, "mediana_views").iloc[0]  # ignora células com poucos vídeos
    melhor_d = duracao.nlargest(1, "mediana_views").iloc[0]
    st.markdown(f"""
1. **Serviços e grupos terapêuticos** – o vídeo típico (mediana de views) tem mais audiência em **{', '.join(t_views)}**.
   Vale avaliar se a clínica tem profissionais e divulgação específicos para esses temas.
2. **Temas para se antecipar** – **{', '.join(t_emerg.tema)}** ganharam espaço nas publicações dos últimos 90 dias
   ({', '.join(f'{v:+.1f} p.p.'.replace('.', ',', 1) for v in t_emerg.variacao_participacao_pp)}). Bons candidatos para novos conteúdos,
   rodas de conversa ou capacitação da equipe.
3. **Onde o público já pensa em terapia** – nos comentários de **{', '.join(t_ajuda)}** a menção a
   psicólogo/terapia/tratamento é mais frequente. Conteúdos desses temas podem terminar com um convite claro
   para agendar uma avaliação.
4. **Formato e horário** – vídeos na faixa **{melhor_d.faixa_duracao.split('-', 1)[1].lower()}** têm a maior mediana de
   visualizações, e o melhor horário observado é **{melhor_h.dia_semana.split('-')[1]},
   {melhor_h.faixa_horaria.split('-', 1)[1].lower()}**.
5. **Linguagem** – use nas redes da clínica as palavras que o próprio público usa (aba *O que o público diz*).
""")
    st.info("Estas recomendações são um ponto de partida automático. A versão final deve ser discutida com a "
            "responsável pela clínica e respeitar o Código de Ética do Psicólogo (CFP) sobre publicidade.")

# ------------------------------------------------------------------ 6. tabelas
with aba[5]:
    for nome, df in [("Q01 Ranking de temas", temas), ("Q03 Temas emergentes", emerg),
                     ("Q05 Intenção de buscar ajuda", ajuda), ("Q06 Dia e horário", horario),
                     ("Q07 Duração", duracao), ("Q02 Evolução mensal", mensal)]:
        with st.expander(nome):
            st.dataframe(df, hide_index=True, width="stretch")
