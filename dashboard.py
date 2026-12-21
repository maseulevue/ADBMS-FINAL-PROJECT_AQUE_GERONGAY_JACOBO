from pathlib import Path

import duckdb
import streamlit as st

DATABASE = Path(__file__).parent / "data" / "retail.duckdb"

st.set_page_config(page_title="Online Retail Dashboard", layout="wide")
st.title("Online Retail Dashboard")
st.caption("Gross sales before cancellations. December 2011 is partial (data ends 9 December).")

if not DATABASE.exists():
    st.error("Database not found. Run extract.py, transform.py, then load.py.")
    st.stop()


def query(sql, params=None):
    """Run SQL and return {column: [values]}, which Streamlit can display."""
    with duckdb.connect(str(DATABASE), read_only=True) as con:
        result = con.execute(sql, params)
        names = [column[0] for column in result.description]
        rows = result.fetchall()
    return {name: [row[i] for row in rows] for i, name in enumerate(names)}


# --- Filters -------------------------------------------------------------
months = query("""SELECT DISTINCT strftime(month, '%Y-%m') AS m
                  FROM gold_monthly_sales ORDER BY m""")["m"]
countries = query("SELECT DISTINCT country FROM gold_monthly_sales ORDER BY 1")["country"]

st.sidebar.header("Filters")
start, end = st.sidebar.select_slider("Months", options=months, value=(months[0], months[-1]))
picked = st.sidebar.multiselect("Countries (empty = all)", countries) or countries

# ? placeholders keep the chosen values separate from the SQL text
where = "WHERE strftime(month, '%Y-%m') BETWEEN ? AND ? AND list_contains(?, country)"
params = [start, end, picked]

# --- KPIs ----------------------------------------------------------------
sales = query(f"""SELECT CAST(SUM(revenue) AS DOUBLE) AS revenue,
                         CAST(SUM(orders) AS BIGINT) AS orders,
                         CAST(SUM(units) AS BIGINT) AS units
                  FROM gold_monthly_sales {where}""", params)

if sales["revenue"][0] is None:
    st.info("No sales match these filters.")
    st.stop()

customers = query(f"""SELECT COUNT(DISTINCT customer_id) AS n
                      FROM gold_customer_sales {where}""", params)["n"][0]
cancelled = query(f"""SELECT COALESCE(CAST(SUM(cancelled_value) AS DOUBLE), 0) AS v
                      FROM gold_cancellations {where}""", params)["v"][0]

revenue, orders = sales["revenue"][0], sales["orders"][0]
top = st.columns(3)
top[0].metric("Revenue", f"£{revenue:,.0f}")
top[1].metric("Orders", f"{orders:,}")
top[2].metric("Average order value", f"£{revenue / orders:,.2f}")
bottom = st.columns(3)
bottom[0].metric("Units sold", f"{sales['units'][0]:,}")
bottom[1].metric("Identified customers", f"{customers:,}")
bottom[2].metric("Cancelled value", f"£{cancelled:,.0f}")

# --- Charts --------------------------------------------------------------
monthly = query(f"""SELECT strftime(month, '%Y-%m') AS month,
                           CAST(SUM(revenue) AS DOUBLE) AS revenue,
                           CAST(SUM(orders) AS BIGINT) AS orders
                    FROM gold_monthly_sales {where}
                    GROUP BY ALL ORDER BY month""", params)

left, right = st.columns(2)
with left:
    st.subheader("Revenue per month (£)")
    st.line_chart(monthly, x="month", y="revenue")
with right:
    st.subheader("Orders per month")
    st.bar_chart(monthly, x="month", y="orders")

with left:
    st.subheader("Top 10 products by revenue")
    products = query(f"""SELECT product || ' (' || stock_code || ')' AS product,
                                CAST(SUM(revenue) AS DOUBLE) AS revenue
                         FROM gold_product_sales {where}
                         GROUP BY ALL ORDER BY revenue DESC LIMIT 10""", params)
    st.bar_chart(products, x="product", y="revenue", horizontal=True, sort="-revenue")
with right:
    st.subheader("Top 10 countries by revenue")
    by_country = query(f"""SELECT country, CAST(SUM(revenue) AS DOUBLE) AS revenue
                           FROM gold_monthly_sales {where}
                           GROUP BY country ORDER BY revenue DESC LIMIT 10""", params)
    st.bar_chart(by_country, x="country", y="revenue", horizontal=True, sort="-revenue")

st.subheader("Top 10 customers")
st.dataframe(query(f"""SELECT customer_id,
                              ROUND(CAST(SUM(revenue) AS DOUBLE), 2) AS revenue,
                              CAST(SUM(orders) AS BIGINT) AS orders
                       FROM gold_customer_sales {where}
                       GROUP BY customer_id ORDER BY revenue DESC LIMIT 10""", params),
             hide_index=True)