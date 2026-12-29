from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from src.agent import ask_agent
from src.data_prep import PROCESSED_PATH, RAW_PATH, prepare_data
from src.metrics import (
    average_revenue_per_customer,
    average_ticket_value,
    cancellation_rate,
    monthly_revenue,
    products_sold,
    top_cities_revenue,
    total_orders,
    total_revenue,
    unique_customers,
)


def format_brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def load_data() -> pd.DataFrame:
    if not PROCESSED_PATH.exists():
        prepare_data()
    return pd.read_csv(PROCESSED_PATH, sep=";", decimal=",")


@st.cache_data
def load_raw_data() -> pd.DataFrame:
    return pd.read_csv(RAW_PATH)


def render_dashboard(filtered_df: pd.DataFrame, raw_df: pd.DataFrame) -> None:
    data = monthly_revenue(filtered_df)
    cities_df = top_cities_revenue(filtered_df, limit=5)

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        with st.container(gap="xxsmall"):
            st.title(":material/space_dashboard: :violet[DataPilot]", anchor=False)
            st.caption("Visão consolidada das vendas por categoria, período e cidade.")
        st.badge("Painel de vendas", icon=":material/space_dashboard:", color="violet")

    st.space("small")

    revenue_panel, secondary_panel = st.columns([1.65, 1])
    revenue_panel.metric(
        ":violet-badge[:material/paid: Receita total]",
        format_brl(total_revenue(filtered_df)),
        border=True,
        height=280,
        chart_data=data["receita"] if not data.empty else [0],
        chart_type="area",
        delta_color="violet",
    )
    with secondary_panel:
        st.metric(
            ":blue-badge[:material/receipt_long: Pedidos]",
            total_orders(filtered_df),
            border=True,
            height=132,
        )
        st.metric(
            ":green-badge[:material/analytics: Ticket médio]",
            format_brl(average_ticket_value(filtered_df)),
            border=True,
            height=132,
        )

    st.space("small")

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric(
        ":violet-badge[:material/person: Receita média / cliente]",
        format_brl(average_revenue_per_customer(filtered_df)),
        border=True,
    )
    kpi2.metric(
        ":blue-badge[:material/groups: Clientes únicos]",
        unique_customers(filtered_df),
        border=True,
    )
    kpi3.metric(
        ":green-badge[:material/inventory_2: Produtos vendidos]",
        products_sold(filtered_df),
        border=True,
    )
    kpi4.metric(
        ":red-badge[:material/cancel: Taxa de cancelamento]",
        f"{cancellation_rate(filtered_df):.2f}%".replace(".", ","),
        border=True,
    )

    st.space("small")

    chart_col1, chart_col2 = st.columns([1.35, 1])

    with chart_col1:
        with st.container(border=True):
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.subheader(":material/show_chart: Receita por mês")
                st.badge("Mensal", color="blue")

            if data.empty:
                st.info("Sem pedidos concluídos para os filtros selecionados.")
            else:
                fig = px.line(data, x="mes", y="receita", markers=True)
                fig.update_traces(
                    line={"color": "#cba6f7", "width": 3},
                    marker={"color": "#b4befe", "size": 7},
                    fill="tozeroy",
                    fillcolor="rgba(203, 166, 247, 0.08)",
                )
                fig.update_layout(
                    height=360,
                    margin={"l": 20, "r": 20, "t": 20, "b": 16},
                    hovermode="x unified",
                    xaxis_title=None,
                    yaxis_title=None,
                )
                fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
                st.plotly_chart(
                    fig,
                    width="stretch",
                    config={"displayModeBar": False, "scrollZoom": False},
                )

    with chart_col2:
        with st.container(border=True):
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.subheader(":material/location_city: Top 5 cidades")
                st.badge("Ranking", color="violet")

            if cities_df.empty:
                st.info("Sem dados de cidades para os filtros selecionados.")
            else:
                ordered = cities_df.sort_values("receita", ascending=True)
                fig_cities = px.bar(
                    ordered,
                    x="receita",
                    y="cidade",
                    orientation="h",
                    text=ordered["receita"].apply(format_brl),
                )
                fig_cities.update_traces(
                    marker_color="#b4befe",
                    textposition="auto",
                )
                fig_cities.update_layout(
                    height=360,
                    margin={"l": 10, "r": 20, "t": 20, "b": 16},
                    xaxis_title=None,
                    yaxis_title=None,
                )
                fig_cities.update_xaxes(tickprefix="R$ ", tickformat="~s")
                st.plotly_chart(
                    fig_cities,
                    width="stretch",
                    config={"displayModeBar": False, "scrollZoom": False},
                )

    st.space("small")

    with st.expander(":material/table_view: Verificar dados brutos e dados limpos"):
        tab_clean, tab_raw = st.tabs(["Base limpa (sales_clean.csv)", "Base bruta (sales.csv)"])
        with tab_clean:
            st.caption(f"Arquivo: `{PROCESSED_PATH}` — {len(filtered_df)} linhas exibidas (com filtro atual).")
            st.dataframe(filtered_df, width="stretch")
        with tab_raw:
            st.caption(f"Arquivo: `{RAW_PATH}` — {len(raw_df)} linhas brutas originais.")
            st.dataframe(raw_df, width="stretch")


def render_chat(df: pd.DataFrame) -> None:
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        with st.container(gap="xxsmall"):
            st.title(":material/chat: :violet[Chat com os dados]", anchor=False)
            st.caption("Pergunte em português. O Python calcula e a IA explica com base nas ferramentas.")
        st.badge("OpenRouter + Tools", icon=":material/smart_toy:", color="blue")

    st.space("small")

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    st.caption("Sugestões rápidas:")
    s1, s2, s3, s4 = st.columns(4)
    suggested_prompt = None
    if s1.button("Resumo geral de vendas", width="stretch"):
        suggested_prompt = "Qual é o resumo geral de vendas?"
    if s2.button("Receita média por cliente", width="stretch"):
        suggested_prompt = "Qual é a receita média por cliente?"
    if s3.button("Top 5 cidades", width="stretch"):
        suggested_prompt = "Quais são as 5 cidades que mais vendem?"
    if s4.button("Vendas de jan a mar/2025", width="stretch"):
        suggested_prompt = "Qual foi a receita e o total de pedidos de 01/01/2025 a 31/03/2025?"

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            tools_used = message.get("tools_used") or []
            if tools_used:
                with st.expander(f"Ferramenta(s) executada(s): {', '.join(t['name'] for t in tools_used)}"):
                    for tool in tools_used:
                        st.markdown(f"**Função:** `{tool['name']}`")
                        st.markdown(f"**Parâmetros:** `{tool['args']}`")
                        st.json(tool["result"])

    user_input = st.chat_input("Pergunte sobre receita, pedidos, cidades, categorias ou períodos...")
    prompt = suggested_prompt or user_input

    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Consultando métricas via ferramenta..."):
                try:
                    response = ask_agent(
                        question=prompt,
                        df=df,
                        history=st.session_state.chat_messages[:-1],
                    )
                    answer = response["answer"]
                    tools_used = response["tools_used"]
                    st.markdown(answer)
                    if tools_used:
                        with st.expander(f"Ferramenta(s) executada(s): {', '.join(t['name'] for t in tools_used)}"):
                            for tool in tools_used:
                                st.markdown(f"**Função:** `{tool['name']}`")
                                st.markdown(f"**Parâmetros:** `{tool['args']}`")
                                st.json(tool["result"])
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": answer, "tools_used": tools_used}
                    )
                except ValueError as err:
                    st.warning(str(err))
                except Exception as err:
                    st.error(
                        "Não foi possível obter resposta do OpenRouter agora. "
                        "Verifique sua chave, conexão ou limite do modelo gratuito.\n\n"
                        f"Detalhes técnicos: `{err}`"
                    )


def main() -> None:
    st.set_page_config(
        page_title="DataPilot",
        page_icon=":material/analytics:",
        layout="wide",
    )

    df = load_data()
    raw_df = load_raw_data()

    with st.sidebar:
        st.subheader(":material/tune: Controle")
        menu = st.radio(
            "Navegação",
            ["Painel", "Chat com os dados"],
            captions=["Métricas e gráficos", "Pergunte em português"],
        )
        st.divider()

        st.caption("Filtre a visualização")
        categories = st.pills(
            "Categorias",
            sorted(df["categoria"].unique()),
            selection_mode="multi",
            width="stretch",
            key="categories",
        )
        st.divider()
        st.caption(f"Base bruta: `{Path(RAW_PATH).as_posix()}`")
        st.caption(f"Base limpa: `{Path(PROCESSED_PATH).as_posix()}`")

    filtered_df = df[df["categoria"].isin(categories)] if categories else df

    if menu == "Painel":
        render_dashboard(filtered_df, raw_df)
    else:
        render_chat(filtered_df)


if __name__ == "__main__":
    main()
