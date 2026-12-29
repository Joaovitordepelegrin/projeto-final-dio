from pathlib import Path
import pandas as pd


RAW_PATH = Path("data/sales.csv")
PROCESSED_PATH = Path("data_processed/sales_clean.csv")

STATUS_MAP = {
    "concluido": "concluido",
    "concluído": "concluido",
    "pago": "concluido",
    "entregue": "concluido",
    "finalizado": "concluido",
    "cancelado": "cancelado",
    "cancelada": "cancelado",
    "estornado": "cancelado",
    "pendente": "pendente",
    "aguardando": "pendente",
}


def normalize_status(value: str) -> str:
    if pd.isna(value):
        return "desconhecido"
    cleaned = str(value).strip().lower()
    return STATUS_MAP.get(cleaned, cleaned)


def parse_price(value) -> float:
    if pd.isna(value):
        return 0.0
    text = str(value).strip().replace("R$", "").strip()
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    return float(text)


def parse_mixed_date(value):
    if pd.isna(value):
        return pd.NaT
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            continue
    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def prepare_data(raw_path: Path = RAW_PATH, output_path: Path = PROCESSED_PATH) -> pd.DataFrame:
    if not raw_path.exists():
        raise FileNotFoundError(f"Arquivo bruto não encontrado: {raw_path}")

    df = pd.read_csv(raw_path)

    # Remove linhas totalmente duplicadas e duplicatas exatas de pedido+produto
    before_rows = len(df)
    df = df.drop_duplicates().copy()
    if {"pedido_id", "produto"}.issubset(df.columns):
        df = df.drop_duplicates(subset=["pedido_id", "produto"], keep="first").copy()
    removed_duplicates = before_rows - len(df)

    # Padroniza colunas de texto
    for col in ("cliente_id", "produto", "categoria", "cidade"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    if "status" in df.columns:
        df["status"] = df["status"].apply(normalize_status)

    # Converte datas em formatos mistos
    df["data"] = df["data"].apply(parse_mixed_date)
    df = df.dropna(subset=["data"]).copy()

    # Converte valores numéricos
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce").fillna(0).astype(int)
    df["preco_unitario"] = df["preco_unitario"].apply(parse_price).round(2)

    # Cria colunas derivadas
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    df["mes"] = df["data"].dt.to_period("M").astype(str)
    df["data"] = df["data"].dt.strftime("%Y-%m-%d")

    df = df.sort_values(["data", "pedido_id"]).reset_index(drop=True)

    # Cria a pasta de saída caso ela não exista
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salva o DataFrame limpo em um novo arquivo CSV
    # index=False evita que o pandas crie uma coluna extra de números sem nome
    df.to_csv(output_path, index=False, decimal=",", sep=";")
    print(f"[Info] Linhas brutas: {before_rows} | Duplicados removidos: {removed_duplicates} | Linhas finais: {len(df)}")
    print(f"\n[Sucesso] O dado limpo foi salvo em '{output_path}'")
    return df


if __name__ == "__main__":
    prepare_data()
