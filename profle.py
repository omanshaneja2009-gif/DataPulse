import csv

file_name = "data/bronze/retail_store_sales_bronze.csv"

with open(file_name, "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

print("BRONZE DATA PROFILE")
print("===================")

print("Total rows:", len(rows))
print("Total columns:", len(reader.fieldnames))

print("\nColumns:")
for column in reader.fieldnames:
    print("-", column)

print("\nMissing values:")

for column in reader.fieldnames:
    missing = 0

    for row in rows:
        if row[column] is None or row[column].strip() == "":
            missing += 1

    print(column, ":", missing)
