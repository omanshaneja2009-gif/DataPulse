# Sample CSV Files

This folder contains CSV files for testing DataPulse's upload and processing flows.

| File | Purpose |
|---|---|
| `sample_messy.csv` | Intentionally messy retail-shaped data for testing the Generic Cleaner flow. |
| `sample_clean.csv` | A cleaner comparison dataset with the same retail-style columns. |
| `sample_retail.csv` | Retail sample with the required 11 headers for testing the full Bronze → Profile → Silver → Quality → Gold pipeline and sales dashboard. |

## How to use

1. Start DataPulse by following the instructions in the root [README](../README.md).
2. Open the upload page at `http://127.0.0.1:5000/uploaddata`.
3. Upload the sample CSV you want to test.

The retail pipeline requires these exact headers:

- `Transaction ID`
- `Customer ID`
- `Category`
- `Item`
- `Price Per Unit`
- `Quantity`
- `Total Spent`
- `Payment Method`
- `Location`
- `Transaction Date`
- `Discount Applied`

A file missing one or more required retail headers is routed to the Generic Cleaner. See the root README for the complete setup and pipeline details.
