# ADBMS Final Project: Online Retail ETL Pipeline

AQUE, HANNAH DENNISSE Y., GERONGAY, RUSJANE K., JACOBO, JYNOBELLE. · Advanced Database Management Systems · SIR AMIEL RYAN JAMES M. NAYVE.

## 1. Project introduction

This project builds an ETL (Extract, Transform, Load) pipeline for two years of online retail transactions, using DuckDB with raw SQL, Parquet files and a Streamlit dashboard. Our code does not use Pandas. Streamlit installs and uses Pandas internally.

## 2. Problem statement and objectives

The raw data is an Excel workbook with duplicate rows, missing customer IDs, cancellations, non-product charges and values that need type conversion. It cannot be used directly for reliable sales reporting.

Objectives:

- Preserve the original data.
- Clean and standardize it with DuckDB SQL.
- Build summary tables for analysis.
- Present the results in an interactive dashboard.

## 3. Dataset description and source

**Online Retail II**, Chen, D., UCI Machine Learning Repository, [dataset page](https://archive.ics.uci.edu/dataset/502/online+retail+ii), DOI 10.24432/C5CG6D, licensed CC BY 4.0. It holds transactions of a UK-based online retailer from December 2009 to December 2011.

| Sheet | Rows |
| --- | --- |
| Year 2009-2010 | 525,461 |
| Year 2010-2011 | 541,910 |
| Total | 1,067,371 |

Columns: Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country.

## 4. ETL pipeline architecture and workflow

| Stage | Script | Output |
| --- | --- | --- |
| Raw | manual download | data/raw/online\_retail\_II.xlsx |
| Extract (Bronze) | extract.py | data/bronze/online\_retail.parquet |
| Transform (Silver) | transform.py | data/silver/online\_retail.parquet |
| Load (Gold) | load.py | data/retail.duckdb |
| Dashboard | dashboard.py | Web page on localhost |

Supporting scripts: inspect\_bronze.py and check\_quality.py.

Setup and run order (Windows):

```
py -m pip install --upgrade duckdb streamlit
py extract.py
py transform.py
py load.py
py -m streamlit run dashboard.py
```

We used Python 3.15.3, DuckDB 2.0.1 and Streamlit 1.68.0.

## 5. Extraction implementation

extract.py reads the sheet names from the workbook, loads every sheet with DuckDB’s Excel extension, and combines them with UNION ALL BY NAME. All values are read as text (all\_varchar) so codes containing letters are not rejected. A source\_sheet column records where each row came from. The result is saved as Parquet without cleaning.

Verification: Bronze has 1,067,371 rows, matching the figure published by UCI.

## 6. Transformation implementation

Findings before cleaning:

| Check | Rows |
| --- | --- |
| Extra exact duplicates | 34,335 (12,133 within the same sheet) |
| Cancelled lines | 19,494 |
| Quantity zero or less | 22,950 |
| Price zero or less | 6,207 |
| Missing Customer ID | 243,007 |
| Missing Description | 4,382 |

The two sheets overlap from 1 to 9 December 2010.

Rules applied:

- Remove exact duplicates, ignoring source\_sheet.
- Trim text, upper-case stock codes, and rename columns to snake\_case.
- Convert quantities, prices and customer IDs to numbers, and Excel serial dates to timestamps.
- Replace a missing description with UNKNOWN. Keep rows with no customer ID.
- Add line\_total, is\_cancelled, is\_product and is\_valid\_sale.

A valid sale is not cancelled, is a product, and has a positive quantity and price. These stock codes are not treated as products: POST, DOT, M, C2, D, S, BANK CHARGES, ADJUST, ADJUST2, AMAZONFEE, B, TEST001, TEST002.

Verification: Silver has 1,033,036 rows, which equals 1,067,371 minus 34,335. Valid sales: 1,003,434 \[confirm from the latest transform.py output\].

## 7. Loading implementation

load.py creates four Gold tables in a DuckDB database, using CREATE OR REPLACE so it can be run again.

| Table | Content | Rows |
| --- | --- | --- |
| gold\_monthly\_sales | Revenue, orders, units by month and country | 562 |
| gold\_product\_sales | Units and revenue by month, country, product | 124,886 |
| gold\_customer\_sales | Revenue and orders by month, country, customer | 25,510 |
| gold\_cancellations | Cancelled orders and value by month, country | 292 |

Verification: Silver and Gold give the same totals: revenue £19,645,617.807, 39,516 orders and 11,188,141 units.

## 8. DuckDB queries

Monthly summary (Load):

```sql
SELECT CAST(date_trunc('month', invoice_date) AS DATE) AS month, country,
       SUM(line_total) AS revenue,
       COUNT(DISTINCT invoice_no) AS orders,
       SUM(quantity) AS units
FROM read_parquet('data/silver/online_retail.parquet')
WHERE is_valid_sale
GROUP BY ALL;
```

Top countries (dashboard, without filters):

```sql
SELECT country, SUM(revenue) AS revenue
FROM gold_monthly_sales
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;
```

Passing results to Streamlit without Pandas: DuckDB’s fetchall() returns plain Python rows. Our query() function turns them into a dictionary of column name to list of values, which Streamlit charts and tables accept. Filter values are passed through ? placeholders.

## 9. Streamlit dashboard features

- Filters for month range and country.
- KPIs: revenue, orders, average order value, units sold, identified customers and cancelled value.
- Charts: revenue per month, orders per month, top 10 products and top 10 countries.
- Table of the top 10 customers.

&#91;Insert screenshot: KPIs and monthly charts\]

&#91;Insert screenshot: top products and countries\]

&#91;Insert screenshot: top customers\]

&#91;Insert screenshot: Norway filter\]

## 10. Results and conclusion

| Measure | Result |
| --- | --- |
| Gross revenue | £19,645,618 |
| Orders | 39,516 |
| Average order value | £497.16 |
| Units sold | 11,188,141 |
| Identified customers | 5,852 |
| Cancelled value (products) | £724,466 |

- Revenue peaks in November in both 2010 and 2011, at over £1.4 million each.
- The United Kingdom is by far the largest market, at roughly 85% of revenue as read from the chart.
- The top customer by revenue is 18102, with £580,987.04 across 145 orders.

Limitations:

- Revenue is gross. Cancelled invoices are excluded, but the original orders they reverse remain.
- Some removed duplicates could be real repeated items on an invoice.
- Customer analysis leaves out rows with no customer ID.
- December 2011 is partial, ending on 9 December.
- Charts skip months that have no sales for the selected filter.
- The data is historical and does not describe current sales.

Conclusion: the pipeline turns the raw workbook into verified, queryable tables and an interactive dashboard, while keeping the original data unchanged.

## Demonstration guide

1. Show the folder structure and the unchanged raw file.
2. Show the verification output of each stage.
3. Open the dashboard and explain the KPIs.
4. Filter to one country, then change the month range.
5. Explain one SQL query and one cleaning rule per member.
