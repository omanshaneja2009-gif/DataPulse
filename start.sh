#!/bin/bash
# Double-click (or: bash start.sh) to start the DataPulse dashboard on Mac/Linux.
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
python3 api.py
