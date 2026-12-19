import csv
import glob
from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "1018_position.csv"
FILE_PATTERN = str(RAW_DIR / "1018_*mm_28.75V.csv")

# Regex to capture optional 'n' (for negative) and the numeric mm value (supports ints or decimals)
pos_regex = re.compile(
    r"1018_(n)?(\d+(?:\.\d+)?)mm_28\.75V\.csv$", re.IGNORECASE
)

matched_files = []
for filepath in glob.glob(FILE_PATTERN):
  filename = Path(filepath).name
  match = pos_regex.match(filename)
  if match:
    is_neg = match.group(1) is not None
    val = float(match.group(2))
    signed_mm = -val if is_neg else val
    # Format as int if it's a whole number (e.g., -5 instead of -5.0), otherwise keep float
    if signed_mm.is_integer():
      signed_mm = int(signed_mm)
    matched_files.append((signed_mm, Path(filepath)))

if not matched_files:
  print(f"No files matching '{FILE_PATTERN}' found in the current directory.")
  exit(1)

# Sort descending (highest positive mm first, down through 0, to most negative mm)
matched_files.sort(key=lambda item: item[0], reverse=True)

combined_rows = []
output_header = None
global_capture_num = 1

for signed_mm, filepath in matched_files:
  with filepath.open(mode="r", newline="") as infile:
    reader = csv.reader(infile)
    header = next(reader, None)

    if not header:
      continue

    # Set up output header once, inserting 'Position_mm' right after 'Capture_Num'
    if output_header is None:
      output_header = [header[0], "Position_mm"] + header[1:]

    for row in reader:
      if not row:
        continue
      new_row = [global_capture_num, signed_mm] + row[1:]
      combined_rows.append(new_row)
      global_capture_num += 1

  print(f"Processed {Path(filepath).name} (Position: {signed_mm} mm)")

with OUTPUT_FILE.open(mode="w", newline="") as outfile:
  writer = csv.writer(outfile)
  writer.writerow(output_header)
  writer.writerows(combined_rows)

print(
    f"\nDone! Combined {len(matched_files)} files ({len(combined_rows)} total"
    f" rows) into '{OUTPUT_FILE}'."
)
