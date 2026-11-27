import os
import pandas as pd

OUTPUT_FILE = "complete_data.csv"

VOLT_FILE = "1018_aligned_voltage.csv"
POS_FILE = (
    "1018_position.csv"
    if os.path.exists("1018_position.csv")
    else "1018_posisition.csv"
)
MAT_FILE = "material.csv"

dfs = []

# 1. Voltage Sweep (1018 material at 0 mm)
if os.path.exists(VOLT_FILE):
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
if os.path.exists(POS_FILE):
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
if os.path.exists(MAT_FILE):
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
