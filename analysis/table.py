from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

SENSOR_SPACING_M = 0.0100  # 1.00 cm
CAPACITANCE_F = 2200e-6  # 2200 uF
VOLTAGE_FIXED_V = 28.75

MASSES_G = {
    "1018": 4.31,
    "laminate": 0.50,
    "stainless": 0.43,
}

VOLT_FILE = PROCESSED_DIR / "1018_aligned_voltage.csv"
POS_FILE = PROCESSED_DIR / "1018_position.csv"
MAT_FILE = PROCESSED_DIR / "material.csv"


def filter_outliers(df, group_col, val_col, iqr_mult=3.0):
  def mask_fn(s):
    q1, q3 = np.percentile(s, (25, 75))
    iqr = q3 - q1
    return (
        s <= (q3 + iqr_mult * iqr)
        if iqr > 0
        else pd.Series(True, index=s.index)
    )

  return df[df.groupby(group_col)[val_col].transform(mask_fn)].copy()


def summarize_group(sub_df, mass_g, voltage_v):
  v = SENSOR_SPACING_M / (sub_df["Skew_ms"] * 1e-3)
  ke_mJ = 0.5 * (mass_g * 1e-3) * (v**2) * 1e3
  pe_mJ = 0.5 * CAPACITANCE_F * (voltage_v**2) * 1e3
  eff_pct = (ke_mJ / pe_mJ) * 100.0
  n = len(v)
  return {
      "N": n,
      "v_mean": v.mean(),
      "v_sem": v.std() / np.sqrt(n),
      "ke_mean": ke_mJ.mean(),
      "ke_sem": ke_mJ.std() / np.sqrt(n),
      "eff_mean": eff_pct.mean(),
      "eff_sem": eff_pct.std() / np.sqrt(n),
  }


rows = []

# 1. Voltage Sweep Peak (1018, x = 0 mm)
df_v = pd.read_csv(VOLT_FILE)
df_v = df_v[pd.to_numeric(df_v["Skew_ms"], errors="coerce") > 0].copy()
df_v["Velocity_mps"] = SENSOR_SPACING_M / (df_v["Skew_ms"] * 1e-3)
clean_v = filter_outliers(df_v, "Voltage_V", "Velocity_mps")

best_v_val = (
    clean_v.groupby("Voltage_V")
    .apply(
        lambda g: summarize_group(g, MASSES_G["1018"], g.name)["eff_mean"],
        include_groups=False,
    )
    .idxmax()
)
s_volt = summarize_group(
    clean_v[clean_v["Voltage_V"] == best_v_val], MASSES_G["1018"], best_v_val
)
rows.append(
    (f"Voltage Sweep Peak ({best_v_val:g} V, x = 0 mm)", "1018 Steel", s_volt)
)

# 2. Position Sweep Peak (1018, 28.75 V)
df_p = pd.read_csv(POS_FILE)
df_p = df_p[pd.to_numeric(df_p["Skew_ms"], errors="coerce") > 0].copy()
df_p["Velocity_mps"] = SENSOR_SPACING_M / (df_p["Skew_ms"] * 1e-3)
clean_p = filter_outliers(df_p, "Position_mm", "Velocity_mps")

best_pos_val = (
    clean_p.groupby("Position_mm")
    .apply(
        lambda g: summarize_group(g, MASSES_G["1018"], VOLTAGE_FIXED_V)[
            "eff_mean"
        ],
        include_groups=False,
    )
    .idxmax()
)
s_pos = summarize_group(
    clean_p[clean_p["Position_mm"] == best_pos_val],
    MASSES_G["1018"],
    VOLTAGE_FIXED_V,
)
rows.append((
    f"Position Sweep Peak ({VOLTAGE_FIXED_V:g} V, x = {best_pos_val:g} mm)",
    "1018 Steel",
    s_pos,
))

# 3. Material Comparison (28.75 V, x = 0 mm)
df_m = pd.read_csv(MAT_FILE)
df_m["Material"] = df_m["Material"].astype(str).str.strip()
df_m = df_m[pd.to_numeric(df_m["Skew_ms"], errors="coerce") > 0].copy()
df_m["Velocity_mps"] = SENSOR_SPACING_M / (df_m["Skew_ms"] * 1e-3)
clean_m = filter_outliers(df_m, "Material", "Velocity_mps")

for mat_key, label in [
    ("1018", "1018 Steel"),
    ("laminate", "Laminated Steel"),
    ("stainless", "Stainless Steel"),
]:
  sub = clean_m[clean_m["Material"] == mat_key]
  if not sub.empty:
    s_mat = summarize_group(sub, MASSES_G[mat_key], VOLTAGE_FIXED_V)
    rows.append((f"Material Trial ({VOLTAGE_FIXED_V:g} V, x = 0 mm)", label, s_mat))

# Print Typst Table
print("""#figure(
  table(
    columns: (auto, auto, auto, auto, auto, auto),
    inset: 6pt,
    align: (left, left, center, right, right, right),
    stroke: none,
    table.hline(),
    table.header(
      [*Experiment Condition*], [*Material*], [*$N$*],
      [*Velocity (m/s)*], [*Kinetic Energy (mJ)*], [*Efficiency (%)*]
    ),
    table.hline(stroke: 0.5pt),""")

for cond, mat, st in rows:
  v_str = f"${st['v_mean']:.2f} plus.minus {st['v_sem']:.2f}$"
  ke_str = f"${st['ke_mean']:.2f} plus.minus {st['ke_sem']:.2f}$"
  eff_str = f"${st['eff_mean']:.2f} plus.minus {st['eff_sem']:.2f}$"
  print(
      f"    [{cond}], [{mat}], [{st['N']}], [{v_str}], [{ke_str}], [{eff_str}],"
  )

print("""    table.hline(),
  ),
  caption: [Summary of peak performance and material comparisons across single-stage coilgun trials (mean $plus.minus$ 1 SEM, $C = 2200\\,\\mu\\text{F}$).]
)""")
