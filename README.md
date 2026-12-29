# Data Pilot

Painel de vendas em Python (**Streamlit + Plotly + Pandas**) com um **agente de IA via OpenRouter** que responde perguntas em português chamando funções Python reais (*tool calling*).

> **Regra principal:** o Python calcula, a IA só explica. Assim o modelo não inventa números.

---

## O que o projeto faz

A aplicação possui **dois menus** na barra lateral:

1. **Painel**
   - Cards de **Receita total** (com gráfico de área embutido), **Pedidos concluídos**, **Ticket médio**, **Receita média por cliente**, **Clientes únicos**, **Produtos vendidos** e **Taxa de cancelamento**.
   - Gráfico de **Receita por mês** (Plotly).
   - Gráfico de **Top 5 cidades que mais vendem** (Plotly).
   - Filtro interativo por **categoria** (`st.pills`).
   - Aba retrátil **"Verificar dados brutos e dados limpos"** para inspecionar `data/sales.csv` e `data_processed/sales_clean.csv` diretamente na tela.

2. **Chat com os dados**
   - Interface de conversa em português conectada ao OpenRouter (`openrouter/free`).
   - O modelo decide sozinho qual ferramenta Python chamar para responder.
   - Cada resposta mostra em um *expander* qual função foi executada, os parâmetros enviados e o JSON exato calculado pelo Python.

---

## De onde vêm os dados

Como a base original não estava presente no ambiente local, foi gerado um arquivo de exemplo realista em **`data/sales.csv`** com **235 registros** (180 pedidos entre janeiro e junho de 2025, 5 categorias e 8 cidades brasileiras).

De propósito, `data/sales.csv` simula problemas comuns de dados brutos:
- Datas em formatos mistos (`AAAA-MM-DD` e `DD/MM/AAAA`);
- Variações no campo `status` (`concluido`, `Concluído`, `pago`, `Entregue`, `CANCELADO`, ` cancelada `, etc.);
- Preços com formatos mistos (`1899.00` e `R$ 1.899,00`);
- Linhas duplicadas para serem removidas pela etapa de limpeza.

O script **`src/data_prep.py`** limpa tudo e salva o resultado em **`data_processed/sales_clean.csv`** usando `;` como separador e `,` como decimal.

Você pode verificar os dados brutos de duas formas simples:
- Abrindo diretamente o arquivo `data/sales.csv` no VS Code ou Excel;
- Ou abrindo o expander **"Verificar dados brutos e dados limpos"** no rodapé do Painel.

---

## Estrutura do projeto

```text
python com IA projeto final/
├── app.py                   # Ponto de entrada para `streamlit run app.py`
├── primeirocontato.py       # Script inicial de inspeção de data/sales.csv
├── assets/
│   ├── painel.png           # Print do painel de vendas
│   └── chat.png             # Print do chat com os dados
├── data/
│   └── sales.csv            # Dados brutos de exemplo
├── data_processed/
│   └── sales_clean.csv      # Dados limpos (sep=";" e decimal=",")
├── src/
│   ├── __init__.py
│   ├── data_prep.py         # Limpeza e padronização dos dados
│   ├── metrics.py           # Funções de cálculo (sempre sobre pedidos concluídos)
│   ├── agent.py             # Integração com OpenRouter e definição das ferramentas
│   └── app.py               # Interface Streamlit (Painel + Chat)
├── .env.example             # Modelo de variáveis de ambiente
├── .gitignore               # Impede versionamento do .env e caches
├── requirements.txt         # Dependências do projeto
└── README.md                # Documentação
```

---

## Como instalar, configurar e rodar

1. **Entre na pasta do projeto e instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Se estiver na pasta `DIO`, entre antes com `cd "python com IA projeto final"`. Se clonou do GitHub, entre na pasta do repositório.)*

2. **Configure a chave do OpenRouter:**
   - Crie uma conta gratuita em [openrouter.ai](https://openrouter.ai/) e gere uma API key.
   - Copie `.env.example` para `.env`:
     ```bash
     # Windows (PowerShell / CMD)
     copy .env.example .env

     # Linux / macOS
     cp .env.example .env
     ```
   - Preencha `OPENROUTER_API_KEY` no arquivo `.env` (o modelo padrão já é `openrouter/free`).
   - O arquivo `.env` está protegido no `.gitignore` — apenas `.env.example` vai para o GitHub.

3. **Execute a limpeza dos dados (opcional, pois o app também gera automaticamente se faltar):**
   ```bash
   python -m src.data_prep
   ```

4. **Rode o painel com Streamlit:**
   ```bash
   streamlit run app.py
   ```
   *(Caso apareça `Error: Invalid value: File does not exist: app.py`, entre na pasta do projeto antes:)*
   ```bash
   cd "python com IA projeto final"
   streamlit run app.py
   ```

> **Dica:** o modelo gratuito `openrouter/free` tem limite de uso e pode variar de velocidade. Se trocar de modelo no `.env`, confira no OpenRouter se ele suporta **tool calling** (chamada de ferramentas).

---

## Ferramentas que o modelo de IA pode chamar

Definidas em `src/agent.py`, cada uma aponta para uma função real em `src/metrics.py`:

| Ferramenta | Parâmetros | O que retorna |
| :--- | :--- | :--- |
| `get_sales_summary` | — | Receita total, pedidos concluídos, produtos vendidos, clientes únicos, ticket médio, receita média por cliente e taxa de cancelamento. |
| `get_monthly_revenue` | — | Receita mensal de pedidos concluídos. |
| `get_average_revenue_per_customer` | — | Receita média por cliente único *(melhoria)*. |
| `get_cancellation_rate` | — | Taxa percentual de pedidos cancelados sobre o total de pedidos. |
| `get_top_cities` | `limit` (opcional, padrão `5`) | Ranking das cidades com maior receita *(melhoria)*. |
| `get_revenue_by_category` | `category` (opcional) | Métricas de uma categoria específica ou de todas *(melhoria)*. |
| `get_metrics_by_period` | `start_date`, `end_date` (`AAAA-MM-DD`) | Todas as métricas filtradas por período de datas *(melhoria)*. |

---

## Melhorias implementadas além do básico

1. **Nova métrica:** Receita média por cliente (`average_revenue_per_customer`), exibida no painel e disponível como ferramenta no chat.
2. **Novo gráfico:** Ranking **Top 5 cidades que mais vendem** em gráfico de barras horizontal no Plotly.
3. **Novas ferramentas com parâmetros:** Consultas por **categoria** (`get_revenue_by_category`) e por **período de datas** (`get_metrics_by_period`).
4. **Portfólio e inspeção de dados:** `README.md` completo, visualização dos dados brutos vs. limpos direto na interface, `.gitignore` e `.env.example` configurados.

---

## Prints do projeto

### Painel de vendas
![Painel DataPilot](assets/painel.png)

### Chat com os dados (`get_sales_summary`)
![Chat com os dados DataPilot](assets/chat.png)
