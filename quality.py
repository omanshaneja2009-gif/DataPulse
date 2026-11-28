import csv

file_name = "data/silver/retail_store_sales_clean.csv"

with open(file_name, "r", encoding="utf-8") as file:

    reader = csv.DictReader(file)
    rows = list(reader)


print("DATA QUALITY REPORT")
print("===================")

tests_passed = 0
tests_total = 5


# Test 1 — Transaction ID

transaction_ids = []

for row in rows:
    transaction_ids.append(row["Transaction ID"])

if len(transaction_ids) == len(set(transaction_ids)):
    print("Transaction ID uniqueness: PASS")
    tests_passed += 1
else:
    print("Transaction ID uniqueness: FAIL")


# Test 2 — Quantity

quantity_test = True

for row in rows:

    try:
        quantity = int(row["Quantity"])

        if quantity <= 0:
            quantity_test = False

    except:
        quantity_test = False


if quantity_test:
    print("Quantity validation: PASS")
    tests_passed += 1
else:
    print("Quantity validation: FAIL")


# Test 3 — Price

price_test = True

for row in rows:

    try:
        price = float(row["Price Per Unit"])

        if price < 0:
            price_test = False

    except:
        price_test = False


if price_test:
    print("Price validation: PASS")
    tests_passed += 1
else:
    print("Price validation: FAIL")


# Test 4 — Total calculation

total_test = True

for row in rows:

    quantity = int(float(row["Quantity"]))
    price = float(row["Price Per Unit"])
    total = float(row["Total Spent"])

    expected = round(quantity * price, 2)

    if total != expected:
        total_test = False


if total_test:
    print("Revenue calculation: PASS")
    tests_passed += 1
else:
    print("Revenue calculation: FAIL")


# Test 5 — Customer ID

customer_test = True

for row in rows:

    if row["Customer ID"].strip() == "":
        customer_test = False


if customer_test:
    print("Customer ID completeness: PASS")
    tests_passed += 1
else:
    print("Customer ID completeness: FAIL")


# Trust score

trust_score = (tests_passed / tests_total) * 100

print()
print("-------------------")
print("Tests passed:", tests_passed, "/", tests_total)
print("DATA TRUST SCORE:", round(trust_score, 2), "%")
