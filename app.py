import argparse
import os
from pathlib import Path
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine,text

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

DATA_FILE = Path(__file__).with_name("yellow_tripdata_2015-01.csv")
CHUNK_SIZE = 100_000
TABLE_NAME = "yellow_taxi_clean_data"


def build_database_url() -> str:
    return f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def get_engine(connection_string: str | None = None):
    database_url = connection_string or os.getenv("DATABASE_URL", build_database_url())
    return create_engine(database_url, pool_pre_ping=True)


def create_table_from_chunk(engine, cleaned_chunk: pd.DataFrame, table_name: str):
    cleaned_chunk.head(0).to_sql(name=table_name, con=engine, if_exists="replace", index=False)


def clean_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    cleaned = chunk.copy()

    cleaned.columns = [col.strip().lower() for col in cleaned.columns]

    datetime_columns = ["tpep_pickup_datetime", "tpep_dropoff_datetime"]
    for col in datetime_columns:
        if col in cleaned.columns:
            cleaned[col] = pd.to_datetime(cleaned[col], errors="coerce")

    string_columns = cleaned.select_dtypes(include=["object"]).columns
    for col in string_columns:
        cleaned[col] = cleaned[col].astype(str).str.strip()
        cleaned[col] = cleaned[col].replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})

    cleaned = cleaned.drop_duplicates()

    critical_columns = [
        "vendorid",
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "passenger_count",
        "trip_distance",
        "fare_amount",
    ]
    for col in critical_columns:
        if col in cleaned.columns:
            cleaned = cleaned.dropna(subset=[col])

    numeric_columns = [
        "passenger_count",
        "trip_distance",
        "fare_amount",
        "extra",
        "mta_tax",
        "tip_amount",
        "tolls_amount",
        "improvement_surcharge",
        "total_amount",
    ]
    for col in numeric_columns:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    if "passenger_count" in cleaned.columns:
        cleaned = cleaned[cleaned["passenger_count"].between(1, 8)]
    if "trip_distance" in cleaned.columns:
        cleaned = cleaned[cleaned["trip_distance"] >= 0]
    if "fare_amount" in cleaned.columns:
        cleaned = cleaned[cleaned["fare_amount"] >= 0]
    if "total_amount" in cleaned.columns:
        cleaned = cleaned[cleaned["total_amount"] >= 0]

    return cleaned.reset_index(drop=True)


def prepare_for_sql(cleaned_chunk: pd.DataFrame) -> pd.DataFrame:
    prepared = cleaned_chunk.copy()
    for col in prepared.columns:
        prepared[col] = prepared[col].where(pd.notna(prepared[col]), None)
    return prepared


def load_and_clean_data_to_postgres(
    csv_path: Path,
    table_name: str = TABLE_NAME,
    chunk_size: int = CHUNK_SIZE,
    connection_string: str | None = None,
) -> dict:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    engine = get_engine(connection_string)

    total_rows_read = 0
    total_rows_written = 0
    first_chunk = True

    for chunk_number, chunk in enumerate(pd.read_csv(csv_path, chunksize=chunk_size, low_memory=False), 1):
        print(f"Processing chunk {chunk_number}...")
        cleaned_chunk = clean_chunk(chunk)
        total_rows_read += len(chunk)

        if cleaned_chunk.empty:
            continue

        prepared_chunk = prepare_for_sql(cleaned_chunk)
        if first_chunk:
            create_table_from_chunk(engine, prepared_chunk, table_name)
            first_chunk = False

        prepared_chunk.to_sql(name=table_name, con=engine, if_exists="append", index=False)
        total_rows_written += len(prepared_chunk)

    print(f"Rows read from CSV: {total_rows_read}")
    print(f"Rows uploaded to PostgreSQL table '{table_name}': {total_rows_written}")
    return {"rows_read": total_rows_read, "rows_written": total_rows_written}


def preview_table(table_name: str = TABLE_NAME, limit: int = 50, connection_string: str | None = None) -> pd.DataFrame:
    engine = get_engine(connection_string)
    query = f"SELECT * FROM {table_name} LIMIT {limit};"
    return pd.read_sql_query(query, engine)


def get_table_summary(data: pd.DataFrame) -> dict:
    summary = {
        "rows": len(data),
        "columns": list(data.columns),
    }
    if "tpep_pickup_datetime" in data.columns:
        dt_series = pd.to_datetime(data["tpep_pickup_datetime"], errors="coerce")
        summary["start_date"] = dt_series.min().date().isoformat() if not dt_series.dropna().empty else "n/a"
        summary["end_date"] = dt_series.max().date().isoformat() if not dt_series.dropna().empty else "n/a"
    if "total_amount" in data.columns:
        summary["avg_total_amount"] = round(float(data["total_amount"].mean()), 2)
    return summary


def main() -> None:
    st.set_page_config(page_title="NYC Taxi Data Explorer", page_icon="🚕", layout="wide")
    st.title("NYC Taxi Data Explorer")
    st.caption("Load the yellow taxi CSV into PostgreSQL and explore the cleaned data in a Streamlit dashboard.")

    with st.sidebar:
        st.header("Controls")
        st.write("Connect to the PostgreSQL database and load the CSV into the table.")
        if st.button("Load CSV into PostgreSQL", type="primary"):
            with st.spinner("Loading and cleaning the data..."):
                try:
                    result = load_and_clean_data_to_postgres(DATA_FILE)
                    st.success(f"Finished loading {result['rows_written']} rows into PostgreSQL.")
                except Exception as exc:
                    st.error(f"Load failed: {exc}")

        st.info(f"Database target: {DB_HOST}:{DB_PORT}/{DB_NAME}")

    try:
        data = preview_table(limit=100)
    except Exception as exc:
        st.error(f"Unable to connect to PostgreSQL. {exc}")
        st.stop()

    if data.empty:
        st.info("No rows are available yet. Use the button in the sidebar to load the CSV.")
        st.stop()

    summary = get_table_summary(data)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Rows", summary["rows"])
    col2.metric("Columns", len(summary["columns"]))
    col3.metric("Start date", summary.get("start_date", "n/a"))
    col4.metric("Avg total amount", summary.get("avg_total_amount", "n/a"))

    st.subheader("Recent rows")
    st.dataframe(data, use_container_width=True, hide_index=True)

    if "tpep_pickup_datetime" in data.columns:
        pickup_hours = pd.to_datetime(data["tpep_pickup_datetime"], errors="coerce").dt.hour
        hour_counts = pickup_hours.value_counts().sort_index()
        st.subheader("Trips by pickup hour")
        st.bar_chart(hour_counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--load", action="store_true", help="Load the CSV into PostgreSQL instead of starting the Streamlit app")
    args = parser.parse_args()

    if args.load:
        load_and_clean_data_to_postgres(DATA_FILE)
        print("\nPreview of uploaded data:")
        print(preview_table())
    else:
        main()
