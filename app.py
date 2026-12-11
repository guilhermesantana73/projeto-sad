"""Dashboard do SAD - Demandas Estudantis da UFS.

Uso:  streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from sad import analise, coletor, db, exemplo
from sad.config import MODO_PUBLICADO, carregar_config

st.set_page_config(page_title="SAD UFS - Demandas Estudantis", page_icon="📊", layout="wide")

ESCURO = st.context.theme.type == "dark"
COR_SERIE = "#338ced" if ESCURO else "#257de0"
COR_TEXTO = "#efefef" if ESCURO else "#191919"
COR_TEXTO_2 = "#9c9c9c" if ESCURO else "#666666"
COR_GRADE = "#383838" if ESCURO else "#e6e6e6"

config = carregar_config()
categorias = config["categorias"]
nomes_categorias = list(categorias)


def layout_base(fig: go.Figure, altura: int) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=0, r=16, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=COR_TEXTO_2, size=13),
        hoverlabel=dict(font_size=13),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=COR_GRADE, zeroline=False, linecolor=COR_GRADE)
    fig.update_yaxes(gridcolor=COR_GRADE, zeroline=False, linecolor=COR_GRADE)
    return fig


# ---------------------------------------------------------------- barra lateral: coleta
# Só no computador local: o dashboard publicado é somente leitura.
if not MODO_PUBLICADO:
    st.sidebar.header("Coleta")
    usuario = coletor.usuario_logado()
    if usuario:
        st.sidebar.caption(f"Sessão do Instagram: @{usuario}")
    else:
        st.sidebar.caption("Sem login no Instagram: sem comentários. Rode `python -m sad.login`.")

    if st.sidebar.button("Coletar do Instagram", type="primary", width="stretch"):
        with st.sidebar.status("Coletando...", expanded=True) as status:
            resumo = coletor.coletar(progresso=st.write)
            status.update(
                label=f"{resumo['posts']} posts, {resumo['comentarios']} comentários",
                state="error" if resumo["erros"] else "complete",
            )

    if st.sidebar.button("Gerar dados de exemplo", width="stretch", help="Grava dados fictícios para testar"):
        db.salvar_itens(exemplo.gerar())
        st.rerun()
    if st.sidebar.button("Apagar dados de exemplo", width="stretch"):
        db.remover_exemplos()
        st.rerun()

# ---------------------------------------------------------------- dados
st.title("Demandas Estudantis da UFS")
if MODO_PUBLICADO:
    itens, exportado_em = db.carregar_publicado()
    atualizado = pd.Timestamp(exportado_em).tz_convert("America/Maceio")
    st.caption(
        "Ranking das demandas mais populares entre os estudantes, a partir de posts e comentários "
        f"do Instagram. Dados atualizados em {atualizado:%d/%m/%Y às %H:%M}."
    )
else:
    itens = db.carregar_itens()
    st.caption("Ranking das demandas mais populares entre os estudantes, a partir de posts e comentários do Instagram.")

if itens.empty:
    st.info(
        "Ainda não há dados publicados." if MODO_PUBLICADO else
        "Ainda não há dados. Use **Coletar do Instagram** ou **Gerar dados de exemplo** na barra lateral."
    )
    st.stop()

if itens["exemplo"].any():
    st.warning(
        "Parte dos dados exibidos é **fictícia** (dados de exemplo). "
        "Use **Apagar dados de exemplo** antes de usar o painel para decisões."
    )

# ---------------------------------------------------------------- barra lateral: filtros
st.sidebar.header("Filtros")
data_min, data_max = itens["data"].min().date(), itens["data"].max().date()
periodo = st.sidebar.date_input("Período", value=(data_min, data_max), min_value=data_min, max_value=data_max,
                                format="DD/MM/YYYY")
inicio, fim = (periodo[0], periodo[1]) if len(periodo) == 2 else (periodo[0], data_max)

origens = sorted(itens["origem"].unique())
origens_sel = st.sidebar.multiselect("Origem", origens, default=origens)
tipos_sel = st.sidebar.multiselect(
    "Tipo", ["post", "comentario"], default=["post", "comentario"],
    format_func={"post": "Posts", "comentario": "Comentários"}.get,
)

st.sidebar.header("Pesos do score")
pesos = {
    "mencao": st.sidebar.number_input("Por menção", min_value=0, value=int(config["pesos"]["mencao"])),
    "curtida": st.sidebar.number_input("Por curtida", min_value=0, value=int(config["pesos"]["curtida"])),
    "resposta": st.sidebar.number_input("Por resposta", min_value=0, value=int(config["pesos"]["resposta"])),
}

filtro = (
    itens["data"].dt.date.between(inicio, fim)
    & itens["origem"].isin(origens_sel)
    & itens["tipo"].isin(tipos_sel)
)
itens_f = itens[filtro]
if itens_f.empty:
    st.info("Nenhum item no filtro selecionado.")
    st.stop()

classificados = analise.classificar(itens_f, categorias)
rank = analise.ranking(classificados, pesos, nomes_categorias)
ids_classificados = classificados.dropna(subset=["categoria"])["id"].unique()

# ---------------------------------------------------------------- indicadores
k1, k2, k3, k4 = st.columns(4)
k1.metric("Manifestações analisadas", f"{len(itens_f):,}".replace(",", "."))
k2.metric(
    "Com demanda identificada",
    f"{len(ids_classificados):,}".replace(",", "."),
    f"{len(ids_classificados) / len(itens_f):.0%} do total",
    delta_color="off",
    delta_arrow="off",
)
lider = rank.iloc[0]
k3.metric("Demanda mais popular", lider["categoria"] if lider["score"] else "—",
          f"{lider['participacao']:.0%} do score total" if lider["score"] else None,
          delta_color="off", delta_arrow="off")
k4.metric("Período analisado", f"{(fim - inicio).days + 1} dias",
          f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}", delta_color="off", delta_arrow="off")

# ---------------------------------------------------------------- ranking
st.subheader("Ranking de popularidade")
st.caption(
    f"Score = {pesos['mencao']} × menções + {pesos['curtida']} × curtidas + "
    f"{pesos['resposta']} × respostas"
)
ordem = rank.iloc[::-1]  # plotly desenha de baixo para cima
fig_rank = go.Figure(go.Bar(
    x=ordem["score"],
    y=ordem["categoria"],
    orientation="h",
    marker=dict(color=COR_SERIE, cornerradius=4),
    text=[f"{s:,.0f}".replace(",", ".") for s in ordem["score"]],
    textposition="outside",
    textfont=dict(color=COR_TEXTO),
    cliponaxis=False,
    customdata=ordem[["mencoes", "curtidas", "respostas", "participacao"]],
    hovertemplate=(
        "<b>%{y}</b><br>Score: %{x:,.0f}<br>Menções: %{customdata[0]}<br>"
        "Curtidas: %{customdata[1]}<br>Respostas: %{customdata[2]}<br>"
        "Participação: %{customdata[3]:.0%}<extra></extra>"
    ),
))
layout_base(fig_rank, altura=60 + 38 * len(ordem))
fig_rank.update_layout(bargap=0.35, separators=",.")
fig_rank.update_xaxes(showgrid=True, title=None)
fig_rank.update_yaxes(showgrid=False, tickfont=dict(color=COR_TEXTO))
st.plotly_chart(fig_rank, width="stretch", config={"displayModeBar": False})

with st.expander("Ver tabela do ranking"):
    st.dataframe(
        rank,
        hide_index=True,
        width="stretch",
        column_config={
            "categoria": "Categoria",
            "mencoes": "Menções",
            "curtidas": "Curtidas",
            "respostas": "Respostas",
            "score": st.column_config.NumberColumn("Score", format="%d"),
            "participacao": st.column_config.ProgressColumn(
                "Participação", format="percent", min_value=0, max_value=1
            ),
        },
    )

# ---------------------------------------------------------------- evolução
st.subheader("Evolução semanal das menções")
st.caption("Um painel por categoria, na ordem do ranking, com a mesma escala para comparar.")
semanal = analise.serie_semanal(classificados, nomes_categorias)
if semanal.empty:
    st.info("Nenhuma demanda identificada no período.")
else:
    fig_semana = px.line(
        semanal, x="semana", y="mencoes", facet_col="categoria", facet_col_wrap=3,
        category_orders={"categoria": list(rank["categoria"])},
        facet_row_spacing=0.12, facet_col_spacing=0.05,
    )
    fig_semana.update_traces(
        line=dict(color=COR_SERIE, width=2),
        hovertemplate="Semana de %{x|%d/%m/%Y}<br>Menções: %{y}<extra></extra>",
    )
    fig_semana.for_each_annotation(
        lambda a: a.update(text=a.text.split("=")[-1], font=dict(color=COR_TEXTO, size=13))
    )
    layout_base(fig_semana, altura=620)
    fig_semana.update_layout(margin=dict(t=28))
    fig_semana.update_xaxes(title=None, tickformat="%d/%m")
    fig_semana.update_yaxes(title=None, rangemode="tozero")
    st.plotly_chart(fig_semana, width="stretch", config={"displayModeBar": False})

# ---------------------------------------------------------------- evidências
st.subheader("O que os estudantes estão dizendo")
categoria_sel = st.selectbox("Categoria", list(rank["categoria"]))
evidencias = (
    classificados[classificados["categoria"] == categoria_sel]
    .sort_values(["curtidas", "respostas"], ascending=False)
)
st.dataframe(
    evidencias[["texto", "curtidas", "respostas", "origem", "data", "url"]].head(50),
    hide_index=True,
    width="stretch",
    column_config={
        "texto": st.column_config.TextColumn("Manifestação", width="large"),
        "curtidas": "Curtidas",
        "respostas": "Respostas",
        "origem": "Origem",
        "data": st.column_config.DatetimeColumn("Data", format="DD/MM/YYYY"),
        "url": st.column_config.LinkColumn("Link", display_text="abrir"),
    },
)

with st.expander("Manifestações sem categoria (use para ajustar as palavras-chave no config.toml)"):
    sem_categoria = classificados[classificados["categoria"].isna()].sort_values("curtidas", ascending=False)
    st.dataframe(
        sem_categoria[["texto", "curtidas", "origem", "data"]].head(100),
        hide_index=True,
        width="stretch",
        column_config={
            "texto": st.column_config.TextColumn("Manifestação", width="large"),
            "data": st.column_config.DatetimeColumn("Data", format="DD/MM/YYYY"),
        },
    )
