# Runtime Data

This folder holds local files created or used while DataPulse processes uploads.

## Pipeline folders

| Folder | Role |
|---|---|
| `raw/` | Raw uploaded CSV files |
| `bronze/` | Bronze-stage ingestion outputs |
| `silver/` | Cleaned records and rejected-row outputs from the Silver stage |
| `gold/` | Gold-stage customer/product dimensions and sales fact output |

Generated runtime files are intentionally excluded from Git by the root `.gitignore`. The `.gitkeep` files preserve the empty folder structure in the repository.

Do not place reusable test datasets here; keep those in [samples](../samples/README.md). See the root [README](../README.md) for the pipeline architecture.
