import pandas as pd


def pedidos_concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"]


def total_revenue(df: pd.DataFrame) -> float:
    return float(pedidos_concluidos(df)["receita"].sum())


def total_orders(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["pedido_id"].nunique())


def products_sold(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["quantidade"].sum())


def unique_customers(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["cliente_id"].nunique())


def average_ticket_value(df: pd.DataFrame) -> float:
    orders = total_orders(df)
    return float(total_revenue(df) / orders) if orders else 0.0


def average_revenue_per_customer(df: pd.DataFrame) -> float:
    """Métrica nova (evolução): receita média por cliente único com pedido concluído."""
    customers = unique_customers(df)
    return float(total_revenue(df) / customers) if customers else 0.0


def cancellation_rate(df: pd.DataFrame) -> float:
    total = df["pedido_id"].nunique()
    cancelados = df.loc[df["status"] == "cancelado", "pedido_id"].nunique()
    return float(cancelados / total * 100) if total else 0.0


def monthly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    validos = pedidos_concluidos(df)
    if validos.empty:
        return pd.DataFrame(columns=["mes", "receita"])
    return (
        validos.groupby("mes", as_index=False)["receita"]
        .sum()
        .sort_values("mes")
    )


def top_cities_revenue(df: pd.DataFrame, limit: int = 5) -> pd.DataFrame:
    """Evolução: ranking das cidades que mais vendem (pedidos concluídos)."""
    validos = pedidos_concluidos(df)
    if validos.empty:
        return pd.DataFrame(columns=["cidade", "receita", "pedidos"])
    return (
        validos.groupby("cidade", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("receita", ascending=False)
        .head(limit)
        .reset_index(drop=True)
    )


def revenue_by_category(df: pd.DataFrame, category: str | None = None) -> dict:
    """Consulta receita, pedidos e ticket médio para uma categoria ou todas."""
    validos = pedidos_concluidos(df)
    if category:
        filtered = validos[validos["categoria"].str.lower() == category.strip().lower()]
        if filtered.empty:
            available = sorted(validos["categoria"].dropna().unique().tolist())
            return {
                "categoria": category,
                "encontrada": False,
                "categorias_disponiveis": available,
            }
        orders = int(filtered["pedido_id"].nunique())
        revenue = float(filtered["receita"].sum())
        return {
            "categoria": filtered["categoria"].iloc[0],
            "encontrada": True,
            "receita_total": round(revenue, 2),
            "total_pedidos": orders,
            "produtos_vendidos": int(filtered["quantidade"].sum()),
            "ticket_medio": round(revenue / orders, 2) if orders else 0.0,
        }

    grouped = (
        validos.groupby("categoria", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("receita", ascending=False)
    )
    return {
        "categorias": [
            {
                "categoria": row["categoria"],
                "receita_total": round(float(row["receita"]), 2),
                "total_pedidos": int(row["pedidos"]),
            }
            for _, row in grouped.iterrows()
        ]
    }


def metrics_by_period(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """Evolução: ferramenta com parâmetros para consultar métricas em um período."""
    working = df.copy()
    working["_dt"] = pd.to_datetime(working["data"], errors="coerce")

    if start_date:
        start_dt = pd.to_datetime(start_date, errors="coerce")
        if pd.isna(start_dt):
            return {"erro": f"Data inicial inválida: {start_date}. Use o formato AAAA-MM-DD."}
        working = working[working["_dt"] >= start_dt]

    if end_date:
        end_dt = pd.to_datetime(end_date, errors="coerce")
        if pd.isna(end_dt):
            return {"erro": f"Data final inválida: {end_date}. Use o formato AAAA-MM-DD."}
        working = working[working["_dt"] <= end_dt]

    return {
        "data_inicio": start_date or str(df["data"].min()),
        "data_fim": end_date or str(df["data"].max()),
        "receita_total": round(total_revenue(working), 2),
        "total_pedidos": total_orders(working),
        "produtos_vendidos": products_sold(working),
        "clientes_unicos": unique_customers(working),
        "ticket_medio": round(average_ticket_value(working), 2),
        "receita_media_por_cliente": round(average_revenue_per_customer(working), 2),
        "taxa_cancelamento_percentual": round(cancellation_rate(working), 2),
    }


# Aliases em português para manter compatibilidade com os exemplos das aulas
total_pedidos = total_orders
produtos_vendidos = products_sold
clientes_unicos = unique_customers
receita_total = total_revenue
ticket_medio = average_ticket_value
taxa_cancelamento = cancellation_rate
receita_por_mes = monthly_revenue
