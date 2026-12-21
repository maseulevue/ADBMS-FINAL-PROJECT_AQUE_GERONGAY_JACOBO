from pathlib import Path

import duckdb

BRONZE = (Path(__file__).parent / "data" / "bronze" / "online_retail.parquet").as_posix()
source = f"read_parquet('{BRONZE}')"

# Excel stores dates as the number of days since 1899-12-30
date = "(TIMESTAMP '1899-12-30' + to_seconds(ROUND(CAST(InvoiceDate AS DOUBLE) * 86400)))"


def show(title, sql):
    print(f"\n=== {title} ===")
    duckdb.sql(sql).show(max_width=200)


show("Date range per sheet", f"""
    SELECT source_sheet, MIN({date}) AS first_date, MAX({date}) AS last_date
    FROM {source} GROUP BY source_sheet ORDER BY source_sheet""")

show("Exact duplicate rows", f"""
    SELECT
      (SELECT COUNT(*) FROM {source})
        - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM {source})) AS within_same_sheet,
      (SELECT COUNT(*) FROM {source})
        - (SELECT COUNT(*) FROM (SELECT DISTINCT * EXCLUDE (source_sheet) FROM {source})) AS across_all_data""")

show("Problem rows", f"""
    SELECT
      COUNT(*) FILTER (WHERE Invoice LIKE 'C%') AS cancelled,
      COUNT(*) FILTER (WHERE CAST(Quantity AS DOUBLE) <= 0) AS qty_zero_or_less,
      COUNT(*) FILTER (WHERE CAST(Price AS DOUBLE) <= 0) AS price_zero_or_less,
      COUNT(*) FILTER (WHERE "Customer ID" IS NULL) AS no_customer,
      COUNT(*) FILTER (WHERE Description IS NULL) AS no_description
    FROM {source}""")

show("Unusual stock codes (top 15)", f"""
    SELECT StockCode, ANY_VALUE(Description) AS example, COUNT(*) AS n
    FROM {source}
    WHERE NOT regexp_matches(StockCode, '^[0-9]{{5}}')
    GROUP BY StockCode ORDER BY n DESC LIMIT 15""")