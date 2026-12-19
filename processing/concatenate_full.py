from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = PROCESSED_DIR / "complete_data.csv"

VOLT_FILE = PROCESSED_DIR / "1018_aligned_voltage.csv"
POS_FILE = PROCESSED_DIR / "1018_position.csv"
MAT_FILE = PROCESSED_DIR / "material.csv"

dfs = []

# 1. Voltage Sweep (1018 material at 0 mm)
if VOLT_FILE.exists():
  df_v = pd.read_csv(VOLT_FILE)
  df_v.columns = df_v.columns.str.strip()
  df_v["Material"] = "1018"
  df_v["Position_mm"] = 0
  df_v["Experiment"] = "voltage_sweep"
  dfs.append(df_v)
  print(f"Loaded {VOLT_FILE}: {len(df_v)} rows")
else:
  print(f"Warning: {VOLT_FILE} not found.")

# 2. Position Sweep (1018 material at 28.75 V)
if POS_FILE.exists():
  df_p = pd.read_csv(POS_FILE)
  df_p.columns = df_p.columns.str.strip()
  df_p["Material"] = "1018"
  df_p["Voltage_V"] = 28.75
  df_p["Experiment"] = "position_sweep"
  dfs.append(df_p)
  print(f"Loaded {POS_FILE}: {len(df_p)} rows")
else:
  print(f"Warning: {POS_FILE} not found.")

# 3. Material Comparison (28.75 V at 0 mm)
if MAT_FILE.exists():
  df_m = pd.read_csv(MAT_FILE)
  df_m.columns = df_m.columns.str.strip()
  df_m["Material"] = df_m["Material"].astype(str).str.strip()
  df_m["Voltage_V"] = 28.75
  df_m["Position_mm"] = 0
  df_m["Experiment"] = "material_sweep"
  dfs.append(df_m)
  print(f"Loaded {MAT_FILE}: {len(df_m)} rows")
else:
  print(f"Warning: {MAT_FILE} not found.")

if not dfs:
  print("No input CSV files found.")
  exit(1)

# Combine all datasets
combined = pd.concat(dfs, ignore_index=True)

# Re-assign continuous Capture_Num from 1 to N
combined["Capture_Num"] = range(1, len(combined) + 1)

# Arrange columns in a clean, logical order (keeping any extra columns at the end)
primary_cols = [
    "Capture_Num",
    "Experiment",
    "Material",
    "Voltage_V",
    "Position_mm",
    "Timestamp",
    "Skew_ms",
    "C1_Rise_ms",
    "C2_Rise_ms",
]
ordered_cols = [c for c in primary_cols if c in combined.columns] + [
    c for c in combined.columns if c not in primary_cols
]
combined = combined[ordered_cols]

combined.to_csv(OUTPUT_FILE, index=False)
print(
    f"\nDone! Saved {len(combined)} total rows to '{OUTPUT_FILE}' with columns:"
    f" {list(combined.columns)}"
)
