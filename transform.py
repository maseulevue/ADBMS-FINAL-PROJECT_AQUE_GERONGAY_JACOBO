from pathlib import Path

import duckdb

BASE = Path(__file__).parent
BRONZE = (BASE / "data" / "bronze" / "online_retail.parquet").as_posix()
SILVER_PATH = BASE / "data" / "silver" / "online_retail.parquet"
SILVER_PATH.parent.mkdir(parents=True, exist_ok=True)
SILVER = SILVER_PATH.as_posix()

duckdb.sql(f"""
COPY (
    WITH unique_rows AS (
        -- the two sheets overlap, so ignore source_sheet when comparing rows
        SELECT DISTINCT * EXCLUDE (source_sheet)
        FROM read_parquet('{BRONZE}')
    ),
    typed AS (
        SELECT
            TRIM(Invoice) AS invoice_no,
            UPPER(TRIM(StockCode)) AS stock_code,
            COALESCE(TRIM(Description), 'UNKNOWN') AS description,
            CAST(CAST(Quantity AS DOUBLE) AS INTEGER) AS quantity,
            TIMESTAMP '1899-12-30'
                + to_seconds(ROUND(CAST(InvoiceDate AS DOUBLE) * 86400)) AS invoice_date,
            CAST(CAST(Price AS DOUBLE) AS DECIMAL(12, 3)) AS unit_price,
            CAST(CAST("Customer ID" AS DOUBLE) AS INTEGER) AS customer_id,
            TRIM(Country) AS country
        FROM unique_rows
    ),
    flagged AS (
        SELECT *,
            CAST(quantity * unit_price AS DECIMAL(18, 3)) AS line_total,
            starts_with(UPPER(invoice_no), 'C') AS is_cancelled,
                        stock_code NOT IN ('POST', 'DOT', 'M', 'C2', 'D', 'S',
                               'BANK CHARGES', 'ADJUST', 'AMAZONFEE',
                                'B', 'TEST001', 'TEST002', 'ADJUST2') AS is_product
        FROM typed
    )
    SELECT *,
        (NOT is_cancelled AND is_product
         AND quantity > 0 AND unit_price > 0) AS is_valid_sale
    FROM flagged
) TO '{SILVER}' (FORMAT PARQUET)
""")


def show(title, sql):
    print(f"\n=== {title} ===")
    duckdb.sql(sql).show(max_width=200, max_rows=50)


source = f"read_parquet('{SILVER}')"
show("Row counts", f"""
    SELECT COUNT(*) AS silver_rows,
           COUNT(*) FILTER (WHERE is_valid_sale) AS valid_sales,
           COUNT(*) FILTER (WHERE is_cancelled) AS cancelled,
           COUNT(*) FILTER (WHERE customer_id IS NULL) AS no_customer
    FROM {source}""")
show("Columns", f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM {source})")
show("Range of valid sales", f"""
    SELECT MIN(invoice_date) AS first_date, MAX(invoice_date) AS last_date,
           MIN(quantity) AS min_qty, MAX(quantity) AS max_qty,
           MIN(unit_price) AS min_price, MAX(unit_price) AS max_price
    FROM {source} WHERE is_valid_sale""")
show("Other unusual codes still counted as sales", f"""
    SELECT stock_code, ANY_VALUE(description) AS example, COUNT(*) AS n
    FROM {source}
    WHERE is_valid_sale AND NOT regexp_matches(stock_code, '^[0-9]{{5}}')
    GROUP BY stock_code ORDER BY n DESC LIMIT 30""")