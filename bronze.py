import csv
import os
from datetime import datetime

# Input and output files
input_file = "data/raw/retail_store_sales.csv"
output_file = "data/bronze/retail_store_sales_bronze.csv"

# Create bronze folder if it doesn't exist
os.makedirs("data/bronze", exist_ok=True)

# Read raw CSV
with open(input_file, "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    rows = list(reader)
    columns = reader.fieldnames

print("BRONZE INGESTION")
print("----------------")
print("Rows received:", len(rows))
print("Columns:", len(columns))
print("Column names:", columns)

# Adds simple ingestion metadata
for row in rows:
    row["_bronze_ingested_at"] = datetime.now().isoformat()

# Write Bronze CSV
with open(output_file, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=columns + ["_bronze_ingested_at"]
    )

    writer.writeheader()
    writer.writerows(rows)

print()
print("Bronze file created successfully!")
print("Location:", output_file)
