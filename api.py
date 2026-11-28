# =====================================================================
# api.py — DataPulse Dashboard + Pipeline API
# =====================================================================
# What this file does:
#   1. Shows a dashboard (graphs, KPIs, quality table) in the browser.
#   2. Lets the user upload MANY CSV files at the same time.
#   3. Passes every uploaded file through the 5 existing scripts,
#      one by one, in pipeline order:
#          bronze.py -> profle.py -> silver.py -> quality.py -> gold.py
#   4. Has simple login / signup so only your team sees the dashboard.
#
# IMPORTANT RULE — this file never changes the 5 scripts.
# It only RUNS them, exactly as they are, using subprocess.
# The 5 scripts have fixed input/output paths inside them
# (for example bronze.py always reads "data/raw/retail_store_sales.csv"),
# so before running them we copy each uploaded file to that fixed path.
# After the run we copy the fixed outputs to per-file names
# (like "clean_myfile.csv") so many uploaded files can live together.
#
# Everything in this file uses UTF-8 only.
# =====================================================================

from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import subprocess
import sys
import os
import csv
import json
import re
import shutil
import secrets


# ---------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------
# static_folder="static" means files in the "static" folder
# (index.html, app.js, ...) are served directly to the browser.
app = Flask(__name__, static_folder="static", static_url_path="")
# Set DATAPULSE_SECRET_KEY in the environment for a stable key between runs.
# A temporary random key is generated for local development if none is supplied.
app.secret_key = os.environ.get("DATAPULSE_SECRET_KEY") or secrets.token_hex(32)
CORS(app)

# BASE = the folder where this file (api.py) lives.
# Every path below is built from BASE, so the app works
# no matter from which folder you start it. No hardcoded paths.
BASE = os.path.dirname(os.path.abspath(__file__))

# Data folders. makedirs(exist_ok=True) creates them only if missing.
RAW = os.path.join(BASE, "data", "raw")
BRONZE = os.path.join(BASE, "data", "bronze")
SILVER = os.path.join(BASE, "data", "silver")
GOLD = os.path.join(BASE, "data", "gold")
USERS = os.path.join(BASE, "users.json")

for folder in [RAW, BRONZE, SILVER, GOLD]:
    os.makedirs(folder, exist_ok=True)


# ---------------------------------------------------------------------
# Pipeline constants — these mirror the fixed paths inside the 5 scripts
# ---------------------------------------------------------------------
# The 5 scripts, in the order the pipeline needs them.
# bronze makes the raw copy, profle profiles it, silver cleans it,
# quality tests the clean data, gold builds the final tables.
SCRIPTS = ["bronze.py", "profle.py", "silver.py", "quality.py", "gold.py"]

# bronze.py (line 6) always reads exactly this file. We cannot change
# bronze.py, so each uploaded file is copied here before the pipeline runs.
PIPELINE_INPUT = os.path.join(RAW, "retail_store_sales.csv")

# Fixed output files written by the scripts (their names are fixed
# inside bronze.py / silver.py / gold.py).
BRONZE_OUTPUT = os.path.join(BRONZE, "retail_store_sales_bronze.csv")
CLEAN_OUTPUT = os.path.join(SILVER, "retail_store_sales_clean.csv")
REJECTED_OUTPUT = os.path.join(SILVER, "rejected_records.csv")
DIM_CUSTOMER_OUTPUT = os.path.join(GOLD, "dim_customer.csv")
DIM_PRODUCT_OUTPUT = os.path.join(GOLD, "dim_product.csv")
FACT_SALES_OUTPUT = os.path.join(GOLD, "fact_sales.csv")


# ---------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------
def run_script(name, args=None):
    # Run one script as its own Python program.
    # subprocess starts a new process, waits until it finishes,
    # and gives us everything the script printed.
    # args is an optional list of extra command-line arguments,
    # for example ["input.csv", "output.csv"].
    cmd = [sys.executable, name] + (args or [])
    result = subprocess.run(
        cmd,                     # the same Python running Flask + the script
        capture_output=True,     # catch what the script prints (stdout + stderr)
        text=True,               # give the output as text, not bytes
        encoding="utf-8",        # UTF-8 only, nothing else
        cwd=BASE                 # run inside the project folder, so the
                                 # scripts' "data/..." paths resolve correctly
    )
    return result


def count_rows(path):
    # Count data rows in a CSV file (header line not counted).
    # Returns 0 if the file does not exist — no crash, no error.
    if not os.path.exists(path):
        return 0
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f) - 1


def parse_quality(text):
    # quality.py prints its report as plain text, for example:
    #     Transaction ID uniqueness: PASS
    #     ...
    #     DATA TRUST SCORE: 100.0 %
    # This function reads that text and pulls out the 5 test results
    # plus the trust score, so the dashboard can show them nicely.
    tests = []
    for line in text.splitlines():
        m = re.match(r"^\s*(.+?)\s*:\s*(PASS|FAIL)\s*$", line)
        if m:
            tests.append({"name": m.group(1).strip(), "status": m.group(2)})
    trust = 0.0
    m = re.search(r"DATA TRUST SCORE:\s*([\d.]+)", text)
    if m:
        trust = float(m.group(1))
    return tests, trust


def parse_gold_counts(text):
    # gold.py prints "Customers: 7", "Products: 4", "Sales: 20".
    # Pull the customer and product counts out of that text.
    customers, products = 0, 0
    m = re.search(r"Customers:\s*(\d+)", text)
    if m:
        customers = int(m.group(1))
    m = re.search(r"Products:\s*(\d+)", text)
    if m:
        products = int(m.group(1))
    return customers, products


# The column names a retail sales CSV must have.
# The 5 scripts read these exact columns (for example silver.py
# reads row["Transaction ID"]), so a file without them — like a
# players list or any other CSV — can never go through the pipeline.
REQUIRED_COLUMNS = ["Transaction ID", "Customer ID", "Category", "Item",
                    "Price Per Unit", "Quantity", "Total Spent",
                    "Payment Method", "Location", "Transaction Date",
                    "Discount Applied"]


def missing_columns(path):
    # Read just the first row (the header) of a CSV file and
    # return the required columns that are not in it.
    # Empty list means the file has the right shape.
    with open(path, "r", encoding="utf-8") as f:
        header = next(csv.reader(f), [])
    return [c for c in REQUIRED_COLUMNS if c not in header]


def remove_file_artifacts(filename):
    """Remove one uploaded CSV and every output generated for it."""
    targets = [
        os.path.join(RAW, filename),
        os.path.join(BRONZE, "bronze_" + filename),
        os.path.join(SILVER, "clean_" + filename),
        os.path.join(SILVER, "rejected_" + filename),
        os.path.join(SILVER, "quality_" + filename),
        os.path.join(SILVER, "generic_" + filename + ".json"),
        os.path.join(GOLD, "dim_customer_" + filename),
        os.path.join(GOLD, "dim_product_" + filename),
        os.path.join(GOLD, "fact_sales_" + filename),
    ]
    for path in targets:
        if os.path.isfile(path):
            os.remove(path)


def clear_all_uploads():
    """Remove all uploaded CSVs and their per-file generated outputs."""
    names = [n for n in os.listdir(RAW) if n.lower().endswith(".csv")]
    for filename in names:
        remove_file_artifacts(filename)

    # Remove transient outputs left by the fixed-path retail scripts.
    for path in [PIPELINE_INPUT, BRONZE_OUTPUT, CLEAN_OUTPUT, REJECTED_OUTPUT,
                 DIM_CUSTOMER_OUTPUT, DIM_PRODUCT_OUTPUT, FACT_SALES_OUTPUT,
                 os.path.join(SILVER, "_tmp_generic.csv"),
                 os.path.join(SILVER, "_tmp_generic_rej.csv")]:
        if os.path.isfile(path):
            os.remove(path)
    return len(names)


# ---------------------------------------------------------------------
# The pipeline runner — one uploaded file goes through all 5 scripts
# ---------------------------------------------------------------------
def process_file(filename):
    # Step 1: copy the uploaded file to the exact path bronze.py reads.
    # Without this copy bronze.py would never see the new file,
    # because its input path is fixed inside bronze.py.
    source_path = os.path.abspath(os.path.join(RAW, filename))
    pipeline_input_path = os.path.abspath(PIPELINE_INPUT)

    if os.path.normcase(source_path) != os.path.normcase(pipeline_input_path):
        shutil.copyfile(source_path, pipeline_input_path)

    # Step 2: delete the scripts' fixed output files from any earlier run.
    # The scripts sometimes skip writing a file (for example silver.py
    # writes no rejected file when every row is clean). Without deleting
    # first, a stale file from the previous file would be counted by mistake.
    for old in [BRONZE_OUTPUT, CLEAN_OUTPUT, REJECTED_OUTPUT,
                DIM_CUSTOMER_OUTPUT, DIM_PRODUCT_OUTPUT, FACT_SALES_OUTPUT]:
        if os.path.exists(old):
            os.remove(old)

    # Step 3: run the 5 scripts one by one, in pipeline order.
    # We keep what each script printed so the report can show it.
    outputs = {}
    for script in SCRIPTS:
        result = run_script(script)
        outputs[script] = result.stdout
        # If a script crashes, stop here and say which one failed.
        if result.returncode != 0:
            return {"filename": filename, "ok": False,
                    "failed_at": script, "error": result.stderr}

    # Step 4: read the numbers out of the scripts' printed output.
    # quality.py gives the 5 test results + trust score,
    # gold.py gives the customer / product counts.
    tests, trust = parse_quality(outputs["quality.py"])
    customers, products = parse_gold_counts(outputs["gold.py"])

    # Save quality.py's full printed report next to the other outputs,
    # so it is kept per file and can be shown later.
    with open(os.path.join(SILVER, "quality_" + filename),
              "w", encoding="utf-8") as f:
        f.write(outputs["quality.py"])

    # Step 5: the scripts always write to the SAME fixed file names,
    # so the next uploaded file would overwrite this file's results.
    # To keep every file's results, copy the fixed outputs
    # to per-file names (for example "clean_myfile.csv").
    # This is plain file copying — the 5 scripts are not touched.
    copies = [
        (BRONZE_OUTPUT, os.path.join(BRONZE, "bronze_" + filename)),
        (CLEAN_OUTPUT, os.path.join(SILVER, "clean_" + filename)),
        (REJECTED_OUTPUT, os.path.join(SILVER, "rejected_" + filename)),
        (DIM_CUSTOMER_OUTPUT, os.path.join(GOLD, "dim_customer_" + filename)),
        (DIM_PRODUCT_OUTPUT, os.path.join(GOLD, "dim_product_" + filename)),
        (FACT_SALES_OUTPUT, os.path.join(GOLD, "fact_sales_" + filename)),
    ]
    for src, dst in copies:
        if os.path.exists(src):
            shutil.copyfile(src, dst)

    # Step 6: count rows for the report.
    total = count_rows(os.path.join(RAW, filename))
    clean = count_rows(os.path.join(SILVER, "clean_" + filename))
    rejected = count_rows(os.path.join(SILVER, "rejected_" + filename))

    return {"filename": filename, "ok": True, "mode": "retail",
            "total": total,
            "clean": clean, "rejected": rejected,
            "customers": customers, "products": products,
            "trust": trust, "tests": tests,
            "profile": outputs["profle.py"]}


def parse_generic_report(text):
    # generic_clean.py prints:
    #     TOTAL: 40
    #     CLEAN: 36
    #     REJECTED: 4
    # Pull those three numbers out of the text.
    nums = {}
    for key in ["TOTAL", "CLEAN", "REJECTED"]:
        m = re.search(key + r":\s*(\d+)", text)
        nums[key.lower()] = int(m.group(1)) if m else 0
    return nums["total"], nums["clean"], nums["rejected"]


def build_insights(clean_path):
    # Build simple dashboard insights for a generically cleaned file:
    # for every numeric column -> min / max / average,
    # for up to 3 text columns -> the 8 most common values.
    # Returns a dict that the dashboard API sends to the browser.
    with open(clean_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        rows = list(reader)

    numeric = {}
    tops = {}
    text_cols = []   # (column name, {value: count}) for text columns

    for i, col in enumerate(header):
        values = [r[i] for r in rows if i < len(r) and r[i] != ""]
        if not values:
            continue

        # A column is numeric if every value parses as a number.
        nums = []
        is_numeric = True
        for v in values:
            try:
                nums.append(float(v))
            except ValueError:
                is_numeric = False
                break

        if is_numeric:
            numeric[col] = {"min": round(min(nums), 2),
                            "max": round(max(nums), 2),
                            "avg": round(sum(nums) / len(nums), 2)}
        else:
            # Text column: count how often each value appears.
            counts = {}
            for v in values:
                counts[v] = counts.get(v, 0) + 1
            text_cols.append((col, counts))

    # Keep the 3 text columns with the fewest unique values —
    # those are the insightful ones (like Sex or Embarked).
    # A column like Name, where every value is unique, is skipped.
    text_cols.sort(key=lambda x: len(x[1]))
    for col, counts in text_cols[:3]:
        top = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:8]
        tops[col] = [{"value": v, "count": c} for v, c in top]

    return {"columns": header, "rows": len(rows),
            "numeric": numeric, "tops": tops}


def process_generic(filename):
    # The generic path for files that are NOT retail sales files.
    # It runs the separate generic_clean.py helper (the 5 retail
    # scripts are not touched and not used here), then prepares
    # the same per-file outputs the dashboard expects.
    src = os.path.join(RAW, filename)
    tmp_path = os.path.join(SILVER, "_tmp_generic.csv")
    tmp_rej = os.path.join(SILVER, "_tmp_generic_rej.csv")

    # Step 1: run the generic cleaner as its own program.
    result = run_script("generic_clean.py", [src, tmp_path, tmp_rej])
    if result.returncode != 0:
        err = (result.stderr or "").strip().splitlines()
        reason = err[-1] if err else "unknown error"
        return {"filename": filename, "ok": False, "mode": "generic",
                "failed_at": "generic_clean.py", "error": reason}

    # Step 2: read the cleaner's report and move the cleaned file
    # to the per-file name the dashboard reads (clean_<filename>).
    # Rejected rows go to rejected_<filename>, like the retail path.
    total, clean, rejected = parse_generic_report(result.stdout)
    clean_path = os.path.join(SILVER, "clean_" + filename)
    if os.path.exists(tmp_path):
        shutil.move(tmp_path, clean_path)
    rej_path = os.path.join(SILVER, "rejected_" + filename)
    if os.path.exists(tmp_rej):
        shutil.move(tmp_rej, rej_path)

    # Step 3: build dashboard insights and save them per file,
    # so the dashboard can show charts for any csv.
    insights = build_insights(clean_path)
    insights["filename"] = filename
    with open(os.path.join(SILVER, "generic_" + filename + ".json"),
              "w", encoding="utf-8") as f:
        json.dump(insights, f)

    trust = round(clean / total * 100, 1) if total else 0.0

    return {"filename": filename, "ok": True, "mode": "generic",
            "total": total, "clean": clean, "rejected": rejected,
            "customers": 0, "products": 0,
            "trust": trust, "tests": [], "profile": ""}


# ---------------------------------------------------------------------
# Login / signup helpers (users are kept in a small JSON file)
# ---------------------------------------------------------------------
def load_users():
    # Read the users file. Empty dict if it does not exist yet.
    if os.path.exists(USERS):
        with open(USERS, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_users(users):
    # Write the users dict back to the file, in UTF-8.
    with open(USERS, "w", encoding="utf-8") as f:
        json.dump(users, f)


# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------
@app.route("/")
def home():
    # The main dashboard page.
    return send_from_directory("static", "index.html")


@app.route("/uploaddata")
def upload_page():
    # The upload page (pick many CSV files at once).
    return send_from_directory("static", "uploaddata.html")


# ---------------------------------------------------------------------
# API: multiple CSV upload -> real 5-script pipeline
# ---------------------------------------------------------------------
@app.route("/api/upload", methods=["POST"])
def upload_files():
    # The browser sends the files under the key "files"
    # (see uploaddata.js: formData.append("files", f)).
    if "files" not in request.files:
        return jsonify(ok=False, message="No file part in request."), 200

    # getlist collects EVERY selected file, not just the first one.
    # That is what makes this a multiple-file upload.
    files = request.files.getlist("files")

    if not files or files[0].filename == "":
        return jsonify(ok=False, message="No selected files."), 200

    results = []

    for file in files:
        # Skip anything that is not a CSV file.
        if not file or not file.filename.lower().endswith(".csv"):
            continue

        # secure_filename cleans the name so it is safe to save on disk.
        filename = secure_filename(file.filename)

        # Save the uploaded file in data/raw/ with its own name.
        saved_path = os.path.join(RAW, filename)
        file.save(saved_path)

        # Check the file's columns to pick the right cleaning path.
        # If it has all retail columns -> the 5 retail scripts run.
        # If not (any other Kaggle csv) -> the generic cleaner runs.
        # Either way there is no crash and no error.
        missing = missing_columns(saved_path)
        if missing:
            report = process_generic(filename)
        else:
            report = process_file(filename)

        if not report["ok"]:
            # Show the script's real error (last line), not just
            # "pipeline failed", so the problem is easy to find.
            err = (report.get("error") or "").strip().splitlines()
            reason = err[-1] if err else "unknown error"
            return jsonify(ok=False, message="Pipeline failed at "
                           + report["failed_at"] + " for "
                           + report["filename"] + ": " + reason), 200

        # The upload page table needs exactly these fields.
        # "mode" tells which path cleaned the file.
        results.append({"filename": report["filename"],
                        "mode": report["mode"],
                        "total": report["total"],
                        "clean": report["clean"],
                        "rejected": report["rejected"],
                        "customers": report["customers"],
                        "products": report["products"],
                        "trust": report["trust"],
                        "missing_columns": missing})

    if not results:
        return jsonify(ok=False, message="Please upload CSV files only."), 200

    # Count how many files went through each cleaning path,
    # so the message tells the full story.
    retail_n = sum(1 for r in results if r["mode"] == "retail")
    generic_n = len(results) - retail_n
    parts = []
    if retail_n:
        parts.append(str(retail_n) + " retail pipeline")
    if generic_n:
        parts.append(str(generic_n) + " generic clean")
    message = str(len(results)) + " file(s) processed (" + ", ".join(parts) + ")."

    return jsonify(ok=True, message=message, files=results), 200


# ---------------------------------------------------------------------
# API: dashboard data (KPIs + charts + per-file quality table)
# ---------------------------------------------------------------------
@app.route("/api/dashboard")
def dashboard():
    # This endpoint reads the per-file pipeline outputs
    # (clean_<name>.csv etc.) and adds everything up,
    # so the dashboard always shows ALL uploaded files together.
    revenue = 0
    records = 0
    files = []
    by_cat = {}
    by_loc = {}
    by_prod = {}
    by_month = {}

    for name in sorted(os.listdir(RAW)):
        if not name.lower().endswith(".csv"):
            continue

        # Row counts for this file's pipeline outputs.
        # Generic files have no bronze output, so fall back to
        # counting the raw file itself — every file gets a total.
        total = count_rows(os.path.join(BRONZE, "bronze_" + name))
        if total == 0:
            total = count_rows(os.path.join(RAW, name))
        clean = count_rows(os.path.join(SILVER, "clean_" + name))
        rejected = count_rows(os.path.join(SILVER, "rejected_" + name))

        missing = missing_columns(os.path.join(RAW, name))
        files.append({"name": name, "total": total, "clean": clean,
                      "rejected": rejected,
                      "mode": "generic" if missing else "retail",
                      "missing_columns": missing,
                      "trust": round(clean / total * 100, 1) if total else 0})

        # Add this file's clean rows to the KPIs and charts.
        clean_path = os.path.join(SILVER, "clean_" + name)
        if not os.path.exists(clean_path):
            continue

        with open(clean_path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            records += 1

            # Rows from generically cleaned files have no retail
            # columns ("Total Spent" etc.). They are counted above
            # in records, but they stay out of the retail charts —
            # their own numbers live in the File Insights section.
            if "Total Spent" not in row:
                continue

            try:
                amount = float(row.get("Total Spent", 0) or 0)
            except ValueError:
                amount = 0
            revenue += amount

            cat = (row.get("Category", "") or "").strip() or "Unknown"
            by_cat[cat] = by_cat.get(cat, 0) + amount

            loc = (row.get("Location", "") or "").strip() or "Unknown"
            by_loc[loc] = by_loc.get(loc, 0) + amount

            item = (row.get("Item", "") or "").strip() or "Unknown"
            by_prod[item] = by_prod.get(item, 0) + amount

            date = (row.get("Transaction Date", "") or "").strip()
            if len(date) >= 7:
                month = date[:7]  # "2024-04-08" -> "2024-04"
                by_month[month] = by_month.get(month, 0) + amount

    # Top 8 lists for the bar charts, months sorted for the trend line.
    top_cats = sorted(by_cat.items(), key=lambda x: x[1], reverse=True)[:8]
    top_prods = sorted(by_prod.items(), key=lambda x: x[1], reverse=True)[:8]
    months = sorted(by_month.items())

    bronze_total = sum(f["total"] for f in files)
    clean_total = sum(f["clean"] for f in files)

    # Insights for generically cleaned files (any non-retail csv).
    # Each file's insights were saved as generic_<name>.json by
    # process_generic(). The dashboard shows them in their own section.
    generic_files = []
    for name in sorted(os.listdir(RAW)):
        if not name.lower().endswith(".csv"):
            continue
        info_path = os.path.join(SILVER, "generic_" + name + ".json")
        if os.path.exists(info_path):
            with open(info_path, "r", encoding="utf-8") as f:
                generic_files.append(json.load(f))

    return jsonify(
        kpis={"revenue": round(revenue, 2),
              "records": records,
              "files": len(files),
              "trust": round(clean_total / bronze_total * 100, 1)
                       if bronze_total else 0},
        by_category={"labels": [c for c, v in top_cats],
                     "values": [round(v, 2) for c, v in top_cats]},
        by_location={"labels": list(by_loc.keys()),
                     "values": [round(v, 2) for v in by_loc.values()]},
        top_products={"labels": [p for p, v in top_prods],
                      "values": [round(v, 2) for p, v in top_prods]},
        trend={"labels": [m for m, v in months],
               "values": [round(v, 2) for m, v in months]},
        files=files,
        generic_files=generic_files), 200


# ---------------------------------------------------------------------
# API: delete one upload or clear all uploads
# ---------------------------------------------------------------------
@app.route("/api/files/<filename>", methods=["DELETE"])
def delete_upload(filename):
    if not session.get("user_id"):
        return jsonify(ok=False, message="Please log in before deleting files."), 401

    safe_name = secure_filename(filename)
    if not safe_name or safe_name != filename or not filename.lower().endswith(".csv"):
        return jsonify(ok=False, message="Invalid CSV filename."), 400

    raw_path = os.path.join(RAW, filename)
    if not os.path.isfile(raw_path):
        return jsonify(ok=False, message="File not found."), 404

    remove_file_artifacts(filename)
    return jsonify(ok=True, message="Deleted " + filename + "."), 200


@app.route("/api/files/clear", methods=["POST"])
def clear_uploads():
    if not session.get("user_id"):
        return jsonify(ok=False, message="Please log in before deleting files."), 401

    deleted = clear_all_uploads()
    return jsonify(ok=True, deleted=deleted,
                   message=str(deleted) + " uploaded file(s) removed."), 200


# ---------------------------------------------------------------------
# API: signup / login / logout / me
# ---------------------------------------------------------------------
@app.route("/api/signup", methods=["POST"])
def signup():
    # Read JSON sent by the browser: {"id": "...", "password": "..."}.
    data = request.get_json(force=True, silent=True) or {}
    user_id = str(data.get("id", "")).strip()
    password = str(data.get("password", ""))

    if user_id == "" or password == "":
        return jsonify(ok=False, message="Enter ID and password."), 200

    users = load_users()

    if user_id in users:
        return jsonify(ok=False, message="ID already exists."), 200

    # Never store the raw password — store a hash instead.
    users[user_id] = generate_password_hash(password)
    save_users(users)

    return jsonify(ok=True, message="Signup successful."), 200


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(force=True, silent=True) or {}
    user_id = str(data.get("id", "")).strip()
    password = str(data.get("password", ""))

    users = load_users()
    stored = users.get(user_id)

    # Wrong ID or wrong password -> same message, no hints.
    if stored is None or not check_password_hash(stored, password):
        return jsonify(ok=False, message="Invalid ID or password."), 200

    # Remember the login in the session cookie.
    session["user_id"] = user_id

    return jsonify(ok=True, message="Login successful."), 200


@app.route("/api/logout", methods=["POST"])
def logout():
    # Forget the login.
    session.pop("user_id", None)
    return jsonify(ok=True, message="Logged out."), 200


@app.route("/api/me")
def me():
    # The dashboard calls this to know who is logged in.
    user_id = session.get("user_id")
    if user_id:
        return jsonify(user=user_id), 200
    return jsonify(user=None), 401


# ---------------------------------------------------------------------
# Startup: process any raw CSV that has no pipeline outputs yet.
# Retail files go through the 5 scripts, other files through the
# generic cleaner. (On a fresh download the original retail file is
# already processed, so this loop simply skips it.)
# ---------------------------------------------------------------------
for name in os.listdir(RAW):
    if name.lower().endswith(".csv"):
        if not os.path.exists(os.path.join(SILVER, "clean_" + name)):
            if missing_columns(os.path.join(RAW, name)):
                process_generic(name)
            else:
                process_file(name)


if __name__ == "__main__":
    # Start the server: python api.py  ->  http://127.0.0.1:5000
    app.run(host="127.0.0.1", port=5000, debug=False)
