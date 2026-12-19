import argparse
import csv
import select
import sys
import time
from datetime import datetime
from pathlib import Path
import pyvisa

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

parser = argparse.ArgumentParser(
    description="Log oscilloscope skew and rise times in ms on trigger."
)
parser.add_argument(
    "filename",
    nargs="?",
    default="skew_log.csv",
    help="Output CSV filename (default: skew_log.csv)",
)
parser.add_argument(
    "--scope-ip",
    default="10.42.0.64",
    help="Oscilloscope IPv4 address (default: 10.42.0.64)",
)
args = parser.parse_args()
output_arg = Path(args.filename).expanduser()
OUTPUT_FILE = output_arg if output_arg.is_absolute() else RAW_DIR / output_arg
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

CSV_HEADER = [
    "Capture_Num",
    "Timestamp",
    "Skew_ms",
    "C1_Rise_ms",
    "C2_Rise_ms",
]


def parse_scpi_ms(raw_str):
  """Convert SCPI measurement string (in seconds) to milliseconds, returning None if invalid/NaN."""
  try:
    val = float(raw_str)
    if val > 1e30 or val != val:  # Catch 9.9E+37 overflow or NaN
      return None
    return val * 1000.0
  except ValueError:
    return None  # Catch '****'


def rewrite_csv(filepath, rows):
  """Rewrite the CSV file from the current list of valid rows."""
  with open(filepath, mode="w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(CSV_HEADER)
    writer.writerows(rows)


def check_for_enter_undo(rows):
  """Check non-blockingly if the user pressed Enter; if so, remove the last saved row."""
  readable, _, _ = select.select([sys.stdin], [], [], 0)
  if readable:
    sys.stdin.readline()  # Consume the Enter keypress
    if rows:
      removed = rows.pop()
      rewrite_csv(OUTPUT_FILE, rows)
      print(
          f"[Undo] Removed entry #{removed[0]} (Skew: {removed[2]:.6g} ms)."
          f" Current count: {len(rows)}"
      )
    else:
      print("[Undo] No saved entries to remove.")


rm = pyvisa.ResourceManager("@py")
scope = rm.open_resource(f"TCPIP0::{args.scope_ip}::inst0::INSTR")
scope.timeout = 5000

# Set horizontal timebase to 20 ms/div (0.02 s)
scope.write(":TIMebase:SCALe 0.02")

# Configure Advanced Measurements:
# P1 = Skew (C1 -> C2), P2 = C1 Rise Time, P3 = C2 Rise Time
scope.write(":MEASure:MODE ADVanced")

scope.write(":MEASure:ADVanced:P1 ON")
scope.write(":MEASure:ADVanced:P1:TYPE SKEW")
scope.write(":MEASure:ADVanced:P1:SOURce1 C1")
scope.write(":MEASure:ADVanced:P1:SOURce2 C2")

scope.write(":MEASure:ADVanced:P2 ON")
scope.write(":MEASure:ADVanced:P2:TYPE RISE")
scope.write(":MEASure:ADVanced:P2:SOURce1 C1")

scope.write(":MEASure:ADVanced:P3 ON")
scope.write(":MEASure:ADVanced:P3:TYPE RISE")
scope.write(":MEASure:ADVanced:P3:SOURce1 C2")

print(f"Connected to: {scope.query('*IDN?').strip()}")
print(f"Timebase set to 20 ms/div. Logging valid triggers (in ms) to: {OUTPUT_FILE}")
print("Waiting for triggers (first capture will be ignored)...")
print("Controls: Press [Enter] to undo/remove the last entry | [Ctrl+C] to stop.")

raw_trigger_count = 0
saved_rows = []

# Initialize CSV with header
rewrite_csv(OUTPUT_FILE, saved_rows)

try:
  while True:
    # 1. Arm the oscilloscope for a single trigger event
    scope.write(":TRIGger:MODE SINGle")

    # 2. Wait until the trigger fires and acquisition stops (also listen for Enter)
    while True:
      check_for_enter_undo(saved_rows)
      status = scope.query(":TRIGger:STATus?").strip()
      if status == "Stop":
        break
      time.sleep(2)

    # 3. Query Skew (P1), C1 Rise (P2), and C2 Rise (P3)
    raw_skew = scope.query(":MEASure:ADVanced:P1:VALue?").strip()
    raw_c1_rise = scope.query(":MEASure:ADVanced:P2:VALue?").strip()
    raw_c2_rise = scope.query(":MEASure:ADVanced:P3:VALue?").strip()
    timestamp = datetime.now().isoformat()
    raw_trigger_count += 1

    skew_ms = parse_scpi_ms(raw_skew)
    c1_rise_ms = parse_scpi_ms(raw_c1_rise)
    c2_rise_ms = parse_scpi_ms(raw_c2_rise)

    # Ignore the very first capture
    if raw_trigger_count == 1:
      print(
          f"[Ignored initial trigger] | {timestamp} | Skew: {skew_ms} ms | C1"
          f" Rise: {c1_rise_ms} ms | C2 Rise: {c2_rise_ms} ms"
      )
      continue

    # Discard NaN skew entries (print to terminal only)
    if skew_ms is None:
      print(
          f"[Discarded NaN] | {timestamp} | Skew: NaN | C1 Rise:"
          f" {c1_rise_ms} ms | C2 Rise: {c2_rise_ms} ms (not saved)"
      )
      continue

    # Discard negative skew entries (print to terminal only)
    if skew_ms < 0:
      print(
          f"[Discarded Negative] | {timestamp} | Skew: {skew_ms:.6g} ms | C1"
          f" Rise: {c1_rise_ms} ms | C2 Rise: {c2_rise_ms} ms (not saved)"
      )
      continue

    # Format rise times
    c1_rise_out = round(c1_rise_ms, 9) if c1_rise_ms is not None else "NaN"
    c2_rise_out = round(c2_rise_ms, 9) if c2_rise_ms is not None else "NaN"
    skew_out = round(skew_ms, 9)

    # Append valid entry, save to CSV, and print to terminal
    capture_num = len(saved_rows) + 1
    row = [capture_num, timestamp, skew_out, c1_rise_out, c2_rise_out]
    saved_rows.append(row)
    rewrite_csv(OUTPUT_FILE, saved_rows)

    print(
        f"#{capture_num} | {timestamp} | Skew: {skew_out} ms | C1 Rise:"
        f" {c1_rise_out} ms | C2 Rise: {c2_rise_out} ms"
    )

except KeyboardInterrupt:
  print(
      f"\nLogging stopped. Saved {len(saved_rows)} valid entries to"
      f" {OUTPUT_FILE}."
  )
finally:
  try:
    scope.write(":SYSTem:LOCal")
  except Exception:
    pass
  scope.close()
