import csv
import glob
from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "1018_aligned_voltage.csv"
FILE_PATTERN = str(RAW_DIR / "1018_aligned_*V.csv")

# Regex to extract the voltage number (e.g., 12.34 from 1018_aligned_12.34V.csv)
voltage_regex = re.compile(r"1018_aligned_(\d+(?:\.\d+)?)V\.csv$", re.IGNORECASE)

matched_files = []
for filepath in glob.glob(FILE_PATTERN):
  filename = Path(filepath).name
  match = voltage_regex.match(filename)
  if match:
    voltage = float(match.group(1))
    matched_files.append((voltage, Path(filepath)))

if not matched_files:
  print(f"No files matching '{FILE_PATTERN}' found in the current directory.")
  exit(1)

# Sort descending so the highest voltage comes first
matched_files.sort(key=lambda item: item[0], reverse=True)

combined_rows = []
output_header = None
global_capture_num = 1

for voltage, filepath in matched_files:
  with filepath.open(mode="r", newline="") as infile:
    reader = csv.reader(infile)
    header = next(reader, None)

    if not header:
      continue

    # Set up the output header once, inserting 'Voltage_V' right after 'Capture_Num'
    if output_header is None:
      output_header = [header[0], "Voltage_V"] + header[1:]

    for row in reader:
      if not row:  # Skip any empty lines
        continue
      # Replace original Capture_Num with global_capture_num and add Voltage_V
      new_row = [global_capture_num, voltage] + row[1:]
      combined_rows.append(new_row)
      global_capture_num += 1

  print(f"Processed {Path(filepath).name} (Voltage: {voltage} V)")

with OUTPUT_FILE.open(mode="w", newline="") as outfile:
  writer = csv.writer(outfile)
  writer.writerow(output_header)
  writer.writerows(combined_rows)

print(
    f"\nDone! Combined {len(matched_files)} files ({len(combined_rows)} total"
    f" rows) into '{OUTPUT_FILE}'."
)
