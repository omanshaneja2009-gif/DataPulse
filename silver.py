import csv
import os

input_file = "data/bronze/retail_store_sales_bronze.csv"
clean_file = "data/silver/retail_store_sales_clean.csv"
rejected_file = "data/silver/rejected_records.csv"

os.makedirs("data/silver", exist_ok=True)

clean_rows = []
rejected_rows = []

with open(input_file, "r", encoding="utf-8") as file:

    reader = csv.DictReader(file)

    for row in reader:

        errors = []

        # -------------------------
        # 1. Check Transaction ID
        # -------------------------

        transaction_id = row["Transaction ID"].strip()

        if transaction_id == "":
            errors.append("Missing Transaction ID")

        # -------------------------
        # 2. Check Quantity
        # -------------------------

        quantity_text = row["Quantity"].strip()

        try:
            quantity = int(float(quantity_text))

            if quantity <= 0:
                errors.append("Quantity must be greater than 0")

        except:
            errors.append("Invalid Quantity")

        # -------------------------
        # 3. Check Price
        # -------------------------

        price_text = row["Price Per Unit"].strip()

        try:
            price = float(price_text)

            if price < 0:
                errors.append("Price cannot be negative")

        except:
            errors.append("Invalid Price")

        # -------------------------
        # 4. Check Total Spent
        # -------------------------

        total_text = row["Total Spent"].strip()

        try:
            total = float(total_text)

        except:
            errors.append("Invalid Total Spent")

        # -------------------------
        # 5. Standardize Category
        # -------------------------

        row["Category"] = row["Category"].strip().title()

        # -------------------------
        # 6. Standardize Location
        # -------------------------

        row["Location"] = row["Location"].strip().title()

        # -------------------------
        # Decide whether row is good
        # -------------------------

        if len(errors) == 0:

            # Calculate trusted total
            row["Total Spent"] = str(round(quantity * price, 2))

            clean_rows.append(row)

        else:

            row["_error"] = " | ".join(errors)

            rejected_rows.append(row)


# -------------------------
# Save clean data
# -------------------------

if clean_rows:

    columns = clean_rows[0].keys()

    with open(clean_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=columns)

        writer.writeheader()
        writer.writerows(clean_rows)


# -------------------------
# Save rejected data
# -------------------------

if rejected_rows:

    columns = rejected_rows[0].keys()

    with open(rejected_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=columns)

        writer.writeheader()
        writer.writerows(rejected_rows)


print("SILVER CLEANING COMPLETE")
print("=========================")

print("Clean records:", len(clean_rows))
print("Rejected records:", len(rejected_rows))

print("\nClean file:")
print(clean_file)

print("\nRejected file:")
print(rejected_file)
