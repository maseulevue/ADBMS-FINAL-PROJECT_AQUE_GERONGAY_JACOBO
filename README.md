# Online Retail ETL Pipeline

ADBMS Final Project (Advanced Database Management Systems)

**Authors:** Aque, Hannah Dennisse Y. · Gerongay, Rusjane K. · Jacobo, Jynobelle

**Instructor:** Sir Amiel Ryan James M. Nayve

## About

An ETL pipeline and interactive dashboard for two years of online retail transactions. Data is processed with **DuckDB** using raw SQL, stored as **Parquet** files and a DuckDB database, and shown in a **Streamlit** dashboard. Our code does not use Pandas.

Full write-up: [Project documentation](ADBMS%20Final%20Project%20Online%20Retail%20ETL%20Pipeline.pdf)

## Dataset

**Online Retail II**, UCI Machine Learning Repository: https://archive.ics.uci.edu/dataset/502/online+retail+ii
Licensed CC BY 4.0. It has 1,067,371 transactions from December 2009 to December 2011, across two sheets.

## Pipeline

| Stage | Script | Output |
| --- | --- | --- |
| Extract (Bronze) | `extract.py` | `data/bronze/online_retail.parquet` |
| Transform (Silver) | `transform.py` | `data/silver/online_retail.parquet` |
| Load (Gold) | `load.py` | `data/retail.duckdb` |
| Dashboard | `dashboard.py` | Streamlit app on localhost |

Supporting scripts: `inspect_bronze.py` (view the Bronze data) and `check_quality.py` (count data problems before cleaning).

## Verified results

- Bronze: 1,067,371 rows, matching the figure published by UCI.
- Silver: 1,033,036 rows after removing 34,335 exact duplicates.
- Gold totals match Silver: £19,645,617.807 revenue, 39,516 orders, 11,188,141 units.

## Dashboard

- Filters: month range and country
- KPIs: revenue, orders, average order value, units sold, identified customers, cancelled value
- Charts: revenue per month, orders per month, top 10 products, top 10 countries
- Table: top 10 customers

## How to run

The `data/` folder is not in this repository, so the dataset must be added first.

1. Install Python, then the libraries:

   ```
   py -m pip install -r requirements.txt
   ```

2. Download the dataset from the link above and place `online_retail_II.xlsx` in `data/raw/` (create the folders if needed).
3. Run the pipeline, one script at a time:

   ```
   py extract.py
   py transform.py
   py load.py
   ```

4. Start the dashboard:

   ```
   py -m streamlit run dashboard.py
   ```

`extract.py` needs an internet connection on its first run, so DuckDB can install its Excel extension.

Tested with Python 3.15.3, DuckDB 2.0.1 and Streamlit 1.68.0 on Windows.

## Folder structure

```
retail_etl/
├── data/                 (not uploaded)
│   ├── raw/              original Excel file
│   ├── bronze/           raw data as Parquet
│   ├── silver/           cleaned data as Parquet
│   └── retail.duckdb     Gold tables
├── extract.py
├── transform.py
├── load.py
├── dashboard.py
├── inspect_bronze.py
├── check_quality.py
├── requirements.txt
└── ADBMS Final Project Online Retail ETL Pipeline.pdf
```
