# Bronze Stage

This directory stores runtime outputs from the Bronze ingestion stage.

The Bronze stage ingests the retail CSV and adds an ingestion timestamp before later pipeline stages process the data. Generated files are ignored by Git; the tracked `.gitkeep` preserves the folder in the repository.

See [bronze.py](../../bronze.py) and the root [README](../../README.md) for the pipeline overview.
