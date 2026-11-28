import csv
import os

input_file = "data/silver/retail_store_sales_clean.csv"

os.makedirs("data/gold", exist_ok=True)

with open(input_file, "r", encoding="utf-8") as file:

    reader = csv.DictReader(file)
    rows = list(reader)


# -------------------------
# CUSTOMER DIMENSION
# -------------------------

customers = {}

for row in rows:

    customer_id = row["Customer ID"]

    if customer_id not in customers:

        customers[customer_id] = {
            "Customer_Key": len(customers) + 1,
            "Customer_ID": customer_id
        }


with open(
    "data/gold/dim_customer.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=["Customer_Key", "Customer_ID"]
    )

    writer.writeheader()

    for customer in customers.values():
        writer.writerow(customer)


# -------------------------
# PRODUCT DIMENSION
# -------------------------

products = {}

for row in rows:

    item = row["Item"]

    if item not in products:

        products[item] = {
            "Product_Key": len(products) + 1,
            "Product": item,
            "Category": row["Category"]
        }


with open(
    "data/gold/dim_product.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "Product_Key",
            "Product",
            "Category"
        ]
    )

    writer.writeheader()

    for product in products.values():
        writer.writerow(product)


# -------------------------
# FACT SALES
# -------------------------

customer_lookup = {
    value["Customer_ID"]: value["Customer_Key"]
    for value in customers.values()
}

product_lookup = {
    value["Product"]: value["Product_Key"]
    for value in products.values()
}


with open(
    "data/gold/fact_sales.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    fields = [
        "Transaction_ID",
        "Customer_Key",
        "Product_Key",
        "Quantity",
        "Price_Per_Unit",
        "Total_Spent",
        "Location"
    ]

    writer = csv.DictWriter(file, fieldnames=fields)

    writer.writeheader()

    for row in rows:

        writer.writerow({

            "Transaction_ID":
                row["Transaction ID"],

            "Customer_Key":
                customer_lookup[row["Customer ID"]],

            "Product_Key":
                product_lookup[row["Item"]],

            "Quantity":
                row["Quantity"],

            "Price_Per_Unit":
                row["Price Per Unit"],

            "Total_Spent":
                row["Total Spent"],

            "Location":
                row["Location"]
        })


print("GOLD LAYER CREATED")
print("==================")

print("Customers:", len(customers))
print("Products:", len(products))
print("Sales:", len(rows))
