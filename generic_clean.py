# =====================================================================
# generic_clean.py — a simple cleaner for ANY csv file.
# =====================================================================
# The 5 pipeline scripts (bronze.py ... gold.py) only understand the
# retail sales columns (Transaction ID, Quantity, ...). A csv file
# downloaded from Kaggle with different columns would crash them.
#
# This script cleans such files in a safe, generic way, without
# knowing anything about their columns:
#   1. Trims extra spaces from headings and from every value.
#   2. Throws away fully empty rows.
#   3. Throws away duplicate rows.
#
# It never changes the 5 scripts. It is a separate helper that the
# Flask app (api.py) runs for non-retail files.
#
# Usage:
#     python generic_clean.py <input_csv> <output_csv> [rejected_csv]
#
# It prints a small report:
#     TOTAL: 40
#     CLEAN: 36
#     REJECTED: 4
#
# Everything here uses UTF-8 only.
# =====================================================================

import csv
import sys


def clean_file(input_path, output_path, rejected_path=None):
    # Read the whole csv file. csv.reader (not DictReader) is used
    # so that even duplicate headings do not cause problems.
    with open(input_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    # Empty file: nothing to clean, report zeros.
    if not rows:
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            pass
        print("TOTAL: 0")
        print("CLEAN: 0")
        print("REJECTED: 0")
        return

    # Step 1: clean the heading row. Strip spaces, and if the same
    # heading appears twice, rename the copies (Name, Name_2, ...).
    raw_header = [h.strip() for h in rows[0]]
    header = []
    seen_names = {}
    for h in raw_header:
        name = h if h != "" else "column"
        if name in seen_names:
            seen_names[name] += 1
            name = "%s_%d" % (name, seen_names[name])
        else:
            seen_names[name] = 1
        header.append(name)

    clean_rows = []
    rejected_rows = []   # the actual rejected rows, kept for the report file
    rejected_empty = 0
    rejected_dupe = 0
    seen_rows = set()

    # Step 2: go through every data row.
    for row in rows[1:]:
        # Strip spaces from every value. Pad short rows so every
        # row has the same number of values as the heading.
        values = [v.strip() for v in row]
        while len(values) < len(header):
            values.append("")
        values = values[:len(header)]

        # Rule 1: fully empty rows are rejected.
        if all(v == "" for v in values):
            rejected_empty += 1
            rejected_rows.append(values)
            continue

        # Rule 2: exact duplicate rows are rejected (first copy kept).
        key = tuple(values)
        if key in seen_rows:
            rejected_dupe += 1
            rejected_rows.append(values)
            continue
        seen_rows.add(key)

        clean_rows.append(values)

    # Step 3: write the clean file in UTF-8.
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(clean_rows)

    # Step 3b: if a rejected path was given, write rejected rows there.
    if rejected_path:
        with open(rejected_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rejected_rows)

    # Step 4: print the report so api.py can read the numbers.
    total = len(rows) - 1
    rejected = rejected_empty + rejected_dupe
    print("TOTAL: %d" % total)
    print("CLEAN: %d" % len(clean_rows))
    print("REJECTED: %d" % rejected)


if __name__ == "__main__":
    # The file paths come from the command line:
    #   python generic_clean.py input.csv output.csv [rejected.csv]
    if len(sys.argv) < 3 or len(sys.argv) > 4:
        print("Usage: python generic_clean.py <input_csv> <output_csv> [rejected_csv]")
        sys.exit(1)
    rejected = sys.argv[3] if len(sys.argv) == 4 else None
    clean_file(sys.argv[1], sys.argv[2], rejected)
