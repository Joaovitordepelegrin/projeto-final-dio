import json
import os
from dotenv import load_dotenv
from openai import OpenAI
import pandas as pd

from src.metrics import (
    average_revenue_per_customer,
    average_ticket_value,
    cancellation_rate,
    metrics_by_period,
    monthly_revenue,
    products_sold,
    revenue_by_category,
    top_cities_revenue,
    total_orders,
    total_revenue,
    unique_customers,
)

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"

SYSTEM_PROMPT = """Você é o Data Pilot, um assistente de análise de vendas em português.
Regras obrigatórias:
1. Sempre use as ferramentas disponíveis para obter qualquer número. Nunca calcule de cabeça nem invente valores.
2. Explique os resultados de forma clara, objetiva e profissional, formatando moeda como R$ X.XXX,XX (ou padrão brasileiro) e percentuais com 2 casas decimais.
3. Todas as métricas de venda consideram apenas pedidos concluídos, exceto a taxa de cancelamento, que compara pedidos cancelados com o total de pedidos.
4. Se o usuário pedir um período de datas, converta para o formato AAAA-MM-DD antes de chamar a ferramenta `metrics_by_period`.
5. Se nenhuma ferramenta cobrir a pergunta, explique educadamente o que você consegue consultar.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_sales_summary",
            "description": (
                "Retorna o resumo geral de vendas de toda a base: receita total, "
                "total de pedidos concluídos, produtos vendidos, clientes únicos, "
                "ticket médio, receita média por cliente e taxa de cancelamento."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_revenue",
            "description": "Retorna a receita total de pedidos concluídos agrupada por mês.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_revenue_per_customer",
            "description": (
                "Calcula especificamente a receita média por cliente único "
                "(receita total dividida pelo número de clientes com pedido concluído)."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cancellation_rate",
            "description": "Calcula a taxa percentual de pedidos cancelados em relação ao total de pedidos.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_cities",
            "description": "Retorna o ranking das cidades que mais geram receita em pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Quantidade de cidades no ranking (padrão: 5).",
                        "default": 5,
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_by_category",
            "description": (
                "Retorna receita total, pedidos e ticket médio por categoria de produto. "
                "Passe 'category' para consultar uma categoria específica."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria desejada (opcional). Ex.: Eletrônicos, Casa, Esportes.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_metrics_by_period",
            "description": (
                "Calcula todas as métricas de vendas filtrando por um período específico de datas. "
                "Use sempre que o usuário mencionar datas, meses específicos ou intervalos."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Data inicial no formato AAAA-MM-DD (ex.: 2025-01-01).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Data final no formato AAAA-MM-DD (ex.: 2025-03-31).",
                    },
                },
                "required": [],
            },
        },
    },
]


def execute_tool(name: str, arguments: dict, df: pd.DataFrame) -> dict:
    if name == "get_sales_summary":
        return {
            "receita_total": round(total_revenue(df), 2),
            "total_pedidos": total_orders(df),
            "produtos_vendidos": products_sold(df),
            "clientes_unicos": unique_customers(df),
            "ticket_medio": round(average_ticket_value(df), 2),
            "receita_media_por_cliente": round(average_revenue_per_customer(df), 2),
            "taxa_cancelamento_percentual": round(cancellation_rate(df), 2),
        }

    if name == "get_monthly_revenue":
        monthly = monthly_revenue(df)
        return {
            "receita_por_mes": [
                {"mes": row["mes"], "receita": round(float(row["receita"]), 2)}
                for _, row in monthly.iterrows()
            ]
        }

    if name == "get_average_revenue_per_customer":
        return {
            "receita_total": round(total_revenue(df), 2),
            "clientes_unicos": unique_customers(df),
            "receita_media_por_cliente": round(average_revenue_per_customer(df), 2),
        }

    if name == "get_cancellation_rate":
        return {
            "taxa_cancelamento_percentual": round(cancellation_rate(df), 2),
            "total_pedidos_geral": int(df["pedido_id"].nunique()),
            "pedidos_cancelados": int(df.loc[df["status"] == "cancelado", "pedido_id"].nunique()),
        }

    if name == "get_top_cities":
        limit = int(arguments.get("limit", 5))
        limit = max(1, min(limit, 20))
        cities = top_cities_revenue(df, limit=limit)
        return {
            "top_cidades": [
                {
                    "cidade": row["cidade"],
                    "receita": round(float(row["receita"]), 2),
                    "pedidos": int(row["pedidos"]),
                }
                for _, row in cities.iterrows()
            ]
        }

    if name == "get_revenue_by_category":
        return revenue_by_category(df, category=arguments.get("category"))

    if name == "get_metrics_by_period":
        return metrics_by_period(
            df,
            start_date=arguments.get("start_date"),
            end_date=arguments.get("end_date"),
        )

    return {"erro": f"Ferramenta desconhecida: {name}"}


def get_client() -> OpenAI:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Chave OPENROUTER_API_KEY não configurada. "
            "Copie .env.example para .env e adicione sua chave do OpenRouter."
        )
    return OpenAI(base_url=OPENROUTER_BASE_URL, api_key=api_key)


def ask_agent(question: str, df: pd.DataFrame, history: list[dict] | None = None) -> dict:
    """Envia a pergunta ao OpenRouter, executa as ferramentas pedidas e retorna a resposta."""
    client = get_client()
    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        for msg in history[-6:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    called_tools = []

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    if assistant_message.tool_calls:
        messages.append(assistant_message)
        for tool_call in assistant_message.tool_calls:
            fn_name = tool_call.function.name
            try:
                fn_args = json.loads(tool_call.function.arguments or "{}")
            except json.JSONDecodeError:
                fn_args = {}

            result = execute_tool(fn_name, fn_args, df)
            called_tools.append({"name": fn_name, "args": fn_args, "result": result})

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

        final_response = client.chat.completions.create(
            model=model,
            messages=messages,
        )
        answer = final_response.choices[0].message.content or "Não foi possível gerar uma explicação."
    else:
        answer = assistant_message.content or "Não recebi resposta do modelo."

    return {"answer": answer, "tools_used": called_tools, "model": model}
