import re
import zipfile
from pathlib import Path

import duckdb

BASE = Path(__file__).parent
SOURCE = BASE / "data" / "raw" / "online_retail_II.xlsx"
BRONZE = BASE / "data" / "bronze" / "online_retail.parquet"
BRONZE.parent.mkdir(parents=True, exist_ok=True)

# An .xlsx file is a zip archive; this reads the names of its sheets
with zipfile.ZipFile(SOURCE) as book:
    xml = book.read("xl/workbook.xml").decode("utf-8")
sheets = re.findall(r'<(?:\w+:)?sheet\s[^>]*?name="([^"]+)"', xml)
print("Sheets found:", sheets)

con = duckdb.connect()
con.execute("INSTALL excel")
con.execute("LOAD excel")

# Read every sheet as text so no value is rejected or converted by guesswork
query = " UNION ALL BY NAME ".join(
    f"""SELECT *, '{name}' AS source_sheet
        FROM read_xlsx('{SOURCE.as_posix()}', sheet = '{name}',
                       header = true, all_varchar = true,
                       stop_at_empty = false)"""
    for name in sheets
)
con.execute(f"COPY ({query}) TO '{BRONZE.as_posix()}' (FORMAT PARQUET)")
print("Saved:", BRONZE)