from pathlib import Path

import duckdb

BRONZE = (Path(__file__).parent / "data" / "bronze" / "online_retail.parquet").as_posix()
source = f"read_parquet('{BRONZE}')"


def show(title, sql):
    print(f"\n=== {title} ===")
    duckdb.sql(sql).show(max_width=200)


show("Total rows", f"SELECT COUNT(*) AS total_rows FROM {source}")
show("Rows per sheet", f"SELECT source_sheet, COUNT(*) AS n FROM {source} GROUP BY ALL ORDER BY 1")
show("Columns and types", f"DESCRIBE SELECT * FROM {source}")
show("First 10 rows", f"SELECT * FROM {source} LIMIT 10")
show("Profile", f"SELECT column_name, null_percentage, approx_unique, min, max FROM (SUMMARIZE SELECT * FROM {source})")