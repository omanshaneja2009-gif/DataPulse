# DataPulse — Retail Data Pipeline & Analytics Dashboard

DataPulse is a local web application for uploading CSV files, processing retail sales data through a Bronze → Silver → Gold pipeline, running data-quality checks, and exploring the results in an interactive dashboard. It also includes a generic CSV-cleaning path for datasets that do not match the retail schema.

## Preview

### Dashboard

![DataPulse desktop dashboard](preview/dash_desk.png)

<p align="center"><img src="preview/dash_phone.png" width="32%" alt="DataPulse mobile dashboard" /></p>

### Upload interface

![DataPulse desktop upload page](preview/up_desk.png)

<p align="center"><img src="preview/up_phone.png" width="32%" alt="DataPulse mobile upload page" /></p>

## Features

- Upload one or more CSV files through the web interface.
- Process retail sales datasets through the five-script pipeline.
- Profile incoming data and report missing values.
- Clean valid rows and separate rejected records.
- Run five data-quality checks and calculate a data-trust score.
- Build customer and product dimensions plus a sales fact table.
- Clean non-retail CSV files using the generic cleaner.
- Explore KPIs, charts and file-level insights in the dashboard.
- See whether each upload used the Retail Pipeline or Generic Cleaner, including missing retail columns.
- Delete an individual upload or clear all uploads; generated per-file outputs are removed with the source CSV.
- Sign up and log in with password hashes stored locally.

## Pipeline architecture

```text
CSV upload
   │
   ├── Retail sales schema ──> Bronze ──> Profile ──> Silver
   │                                                │
   │                                                v
   │                                      Quality checks ──> Gold
   │
   └── Other CSV schemas ───> Generic cleaner ──> File insights

Gold outputs: dim_customer · dim_product · fact_sales

File management: delete one upload or clear all uploads from the File Quality Report.
```

### Retail pipeline scripts

| Script | Responsibility |
|---|---|
| `bronze.py` | Ingests the retail CSV and adds an ingestion timestamp. |
| `profle.py` | Profiles rows, columns and missing values. |
| `silver.py` | Cleans records and separates rejected rows. |
| `quality.py` | Runs five checks and reports a trust score. |
| `gold.py` | Creates customer/product dimensions and a sales fact table. |

`api.py` orchestrates these scripts. The scripts retain their fixed input/output paths; the Flask application copies files into those paths before execution and saves per-upload outputs. `generic_clean.py` handles other CSV schemas separately by trimming whitespace and rejecting empty or duplicate rows.

## Run locally

**Requirements:** Python 3.9+ (or a compatible modern Python version) and pip.

1. Clone or download this repository.
2. Open a terminal in the project folder.
3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python api.py
   ```

5. Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The upload page is at [http://127.0.0.1:5000/uploaddata](http://127.0.0.1:5000/uploaddata).

Windows users can also run `start.bat`; macOS/Linux users can run `bash start.sh`.

On first use, create a local account through the sign-up page. User records are saved in `users.json`, which is excluded from Git. Passwords are stored as hashes, not plaintext.

## Try the sample data

Use `samples/sample_messy.csv` in the upload page to test the generic cleaning flow. The sample is designed to contain intentionally messy records. `samples/sample_clean.csv` is also included for comparison. Use `samples/sample_retail.csv` to test the full retail pipeline and sales charts.

For the retail pipeline, upload a CSV with all 11 exact required headers: `Transaction ID`, `Customer ID`, `Category`, `Item`, `Price Per Unit`, `Quantity`, `Total Spent`, `Payment Method`, `Location`, `Transaction Date` and `Discount Applied`. A CSV missing any of these columns is intentionally routed to the Generic Cleaner. The dashboard and upload report show the selected mode and the missing headers so retail-only charts are not mistaken for failed processing.

## Project structure

```text
DataPulse/
├── api.py
├── bronze.py
├── profle.py
├── silver.py
├── quality.py
├── gold.py
├── generic_clean.py
├── requirements.txt
├── start.bat
├── start.sh
├── static/          # Dashboard and upload interface
│   └── vendor/      # Locally bundled Chart.js
├── samples/         # Generic and retail test CSV files
├── preview/         # Desktop and mobile screenshots
└── data/            # Runtime data; generated files are git-ignored
    ├── raw/
    ├── bronze/
    ├── silver/
    └── gold/
```

## Security and privacy notes

- The Flask debug server is disabled and the app binds to `127.0.0.1` for local use.
- The Flask session key is read from `DATAPULSE_SECRET_KEY`; if unset, a random temporary key is generated at startup. Set the environment variable to a long random value if you need sessions to survive restarts.
- `users.json`, `.env` files and generated pipeline data are excluded from Git.
- This project is a local development/demo application, not a hardened public production service. Do not expose it directly to the public internet without a production server, authentication review, upload limits and deployment-specific security controls.

## Technology

Python · Flask · HTML5 · CSS3 · JavaScript · Chart.js · CSV

## License

No license has been added yet. Unless a license is added, the repository's source code remains under the default copyright terms.
