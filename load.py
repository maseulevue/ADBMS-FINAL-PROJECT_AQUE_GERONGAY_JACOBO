from pathlib import Path

import duckdb

BASE = Path(__file__).parent
SILVER = (BASE / "data" / "silver" / "online_retail.parquet").as_posix()
DATABASE = BASE / "data" / "retail.duckdb"

con = duckdb.connect(str(DATABASE))
silver = f"read_parquet('{SILVER}')"
month = "CAST(date_trunc('month', invoice_date) AS DATE) AS month"

# Sales per month and country
con.execute(f"""
CREATE OR REPLACE TABLE gold_monthly_sales AS
SELECT {month}, country,
       SUM(line_total) AS revenue,
       COUNT(DISTINCT invoice_no) AS orders,
       SUM(quantity) AS units
FROM {silver} WHERE is_valid_sale
GROUP BY ALL
""")

# Product sales, using one name per stock code
con.execute(f"""
CREATE OR REPLACE TABLE gold_product_sales AS
WITH names AS (
    SELECT stock_code, mode(description) AS product
    FROM {silver} WHERE is_valid_sale
    GROUP BY stock_code
),
totals AS (
    SELECT {month}, country, stock_code,
           SUM(quantity) AS units, SUM(line_total) AS revenue
    FROM {silver} WHERE is_valid_sale
    GROUP BY ALL
)
SELECT totals.*, names.product
FROM totals JOIN names USING (stock_code)
""")

# Customer sales (rows without a customer ID cannot be included)
con.execute(f"""
CREATE OR REPLACE TABLE gold_customer_sales AS
SELECT {month}, country, customer_id,
       SUM(line_total) AS revenue,
       COUNT(DISTINCT invoice_no) AS orders
FROM {silver} WHERE is_valid_sale AND customer_id IS NOT NULL
GROUP BY ALL
""")

# Cancellations
con.execute(f"""
CREATE OR REPLACE TABLE gold_cancellations AS
SELECT {month}, country,
       COUNT(DISTINCT invoice_no) AS cancelled_orders,
       -SUM(line_total) AS cancelled_value
FROM {silver} WHERE is_cancelled AND is_product
GROUP BY ALL
""")


def show(title, sql):
    print(f"\n=== {title} ===")
    con.sql(sql).show(max_width=200)


show("Rows per table", """
    SELECT 'gold_monthly_sales' AS table_name, COUNT(*) AS n_rows FROM gold_monthly_sales
    UNION ALL SELECT 'gold_product_sales', COUNT(*) FROM gold_product_sales
    UNION ALL SELECT 'gold_customer_sales', COUNT(*) FROM gold_customer_sales
    UNION ALL SELECT 'gold_cancellations', COUNT(*) FROM gold_cancellations""")

show("Gold must match Silver", f"""
    SELECT 'silver' AS source, SUM(line_total) AS revenue,
           COUNT(DISTINCT invoice_no) AS orders, SUM(quantity) AS units
    FROM {silver} WHERE is_valid_sale
    UNION ALL
    SELECT 'gold', SUM(revenue), SUM(orders), SUM(units) FROM gold_monthly_sales""")

con.close()