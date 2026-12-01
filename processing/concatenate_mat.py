import csv
import os

OUTPUT_FILE = "./data/processed/material.csv"
INPUT_FILES = [
    ("1018", "./data/raw/1018_aligned_28.75V.csv"),
    ("laminate", "./data/raw/laminate_aligned_28.75V.csv"),
    ("stainless", "./data/raw/stainless_aligned_28.75V.csv"),
]

combined_rows = []
output_header = None
global_capture_num = 1

for material, filepath in INPUT_FILES:
  if not os.path.exists(filepath):
    print(f"Warning: '{filepath}' not found, skipping.")
    continue

  with open(filepath, mode="r", newline="") as infile:
    reader = csv.reader(infile)
    header = next(reader, None)

    if not header:
      continue

    if output_header is None:
      output_header = [header[0], "Material"] + header[1:]

    file_rows = 0
    for row in reader:
      if not row:
        continue
      new_row = [global_capture_num, material] + row[1:]
      combined_rows.append(new_row)
      global_capture_num += 1
      file_rows += 1

  print(f"Processed {filepath} (Material: {material}, {file_rows} rows)")

if not combined_rows:
  print("No data rows were found across the specified files.")
  exit(1)

with open(OUTPUT_FILE, mode="w", newline="") as outfile:
  writer = csv.writer(outfile)
  writer.writerow(output_header)
  writer.writerows(combined_rows)

print(
    f"\nDone! Combined {len(combined_rows)} total rows into '{OUTPUT_FILE}'."
)
