from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURE_DIR = Path(__file__).resolve().parent / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

# Global Constants
SENSOR_SPACING_M = 0.0100  # 1.00 cm (10.0 mm) photogate spacing
CAPACITANCE_F = 2200e-6    # 2200 uF capacitor bank
MASS_1018_G = 4.31         # 4.31 g 1018 steel projectile
VOLTAGE_FIXED_V = 28.75    # Operating voltage for position & material sweeps

MASSES_G = {
    "1018": 4.31,
    "laminate": 0.50,
    "stainless": 0.43,
}

# Clean Publication Styling
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.linewidth": 1.1,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 1.1,
    "ytick.major.width": 1.1,
    "legend.frameon": False,
    "legend.fontsize": 10,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def filter_outliers(df, group_col, val_col, iqr_mult=3.0):
  def mask_fn(s):
    q1, q3 = np.percentile(s, (25, 75))
    iqr = q3 - q1
    return s <= (q3 + iqr_mult * iqr) if iqr > 0 else pd.Series(True, index=s.index)

  return df[df.groupby(group_col)[val_col].transform(mask_fn)].copy()


# Load Voltage Sweep Data
df_v = pd.read_csv(PROCESSED_DIR / "1018_aligned_voltage.csv")
df_v.columns = df_v.columns.str.strip()
for c in ["Voltage_V", "Skew_ms", "C1_Rise_ms", "C2_Rise_ms"]:
  df_v[c] = pd.to_numeric(df_v[c], errors="coerce")
df_v = df_v.dropna(subset=["Voltage_V", "Skew_ms", "C1_Rise_ms", "C2_Rise_ms"])
df_v = df_v[df_v["Skew_ms"] > 0].copy()

df_v["Velocity_mps"] = SENSOR_SPACING_M / (df_v["Skew_ms"] * 1e-3)
df_v["Inv_Vel"] = 1.0 / df_v["Velocity_mps"]
clean_v = filter_outliers(df_v, "Voltage_V", "Velocity_mps")

# Plot Figure 1: Photogate Rise Time vs. 1/v
fig, ax = plt.subplots(figsize=(6.5, 4.5))

for col, name, color, marker, y_offset in [
    ("C1_Rise_ms", "Sensor 1", "#D95F02", "o", 10),
    ("C2_Rise_ms", "Sensor 2", "#1B9E77", "s", -16),
]:
  x = clean_v["Inv_Vel"].values
  y_us = clean_v[col].values * 1000.0
  slope_um, intercept_us = np.polyfit(x, y_us, 1)
  x_line = np.linspace(x.min(), x.max(), 100)

  ax.scatter(x, y_us, color=color, alpha=0.25, s=22, marker=marker, edgecolors="none")
  ax.plot(x_line, slope_um * x_line + intercept_us, color=color, linewidth=2.0)

  ax.annotate(
      f"{name}: w = {slope_um:.1f} um, tau_0 = {intercept_us:.1f} us",
      xy=(x_line[-1], slope_um * x_line[-1] + intercept_us),
      xytext=(-6, y_offset),
      textcoords="offset points",
      ha="right",
      fontsize=9.5,
      fontweight="bold",
      color=color,
  )

ax.set_xlabel("Inverse Projectile Velocity, 1/v (s/m)")
ax.set_ylabel("Optical Rise Time, t_rise (us)")
ax.spines["left"].set_position(("outward", 6))
ax.spines["bottom"].set_position(("outward", 6))
plt.savefig(FIGURE_DIR / "fig1_sensor_calibration.png")

mass_1018_kg = MASS_1018_G * 1e-3
clean_v["PE_mJ"] = 0.5 * CAPACITANCE_F * (clean_v["Voltage_V"] ** 2) * 1e3
clean_v["KE_mJ"] = 0.5 * mass_1018_kg * (clean_v["Velocity_mps"] ** 2) * 1e3
clean_v["Eff_pct"] = (clean_v["KE_mJ"] / clean_v["PE_mJ"]) * 100.0

v_sum = (
    clean_v.groupby("Voltage_V")
    .agg(
        N=("KE_mJ", "count"),
        PE_mJ=("PE_mJ", "first"),
        KE_mean=("KE_mJ", "mean"),
        KE_sd=("KE_mJ", "std"),
        Eff_mean=("Eff_pct", "mean"),
        Eff_sd=("Eff_pct", "std"),
    )
    .reset_index()
    .sort_values("Voltage_V")
)
v_sum["KE_sem"] = v_sum["KE_sd"] / np.sqrt(v_sum["N"])
v_sum["Eff_sem"] = v_sum["Eff_sd"] / np.sqrt(v_sum["N"])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))

# Panel (a): KE vs PE
ax1.scatter(
    clean_v["PE_mJ"], clean_v["KE_mJ"],
    color="#4A777A", alpha=0.22, s=20, edgecolors="none", label="Individual shots"
)
ax1.errorbar(
    v_sum["PE_mJ"], v_sum["KE_mean"], yerr=v_sum["KE_sem"],
    fmt="o", color="#111111", ecolor="#111111", elinewidth=1.3,
    capsize=3, markersize=5.5, label="Mean +/- 1 SEM"
)

slope, intercept = np.polyfit(v_sum["PE_mJ"], v_sum["KE_mean"], 1)
pe_fit = np.linspace(v_sum["PE_mJ"].min(), v_sum["PE_mJ"].max(), 100)
ax1.plot(
    pe_fit, slope * pe_fit + intercept, "--", color="#C0392B", linewidth=1.8,
    label=f"Linear fit (slope = {slope*100:.2f}%)"
)

ax1.set_xlabel("Stored Capacitor Energy, PE (mJ)")
ax1.set_ylabel("Projectile Kinetic Energy, KE (mJ)")
ax1.spines["left"].set_position(("outward", 6))
ax1.spines["bottom"].set_position(("outward", 6))
ax1.legend(loc="upper left")
ax1.text(0.02, 0.96, "(a)", transform=ax1.transAxes, fontweight="bold", va="top")

# Panel (b): Total Efficiency vs Voltage
ax2.scatter(
    clean_v["Voltage_V"], clean_v["Eff_pct"],
    color="#4A777A", alpha=0.22, s=20, edgecolors="none"
)
ax2.errorbar(
    v_sum["Voltage_V"], v_sum["Eff_mean"], yerr=v_sum["Eff_sem"],
    fmt="-o", color="#111111", ecolor="#111111", elinewidth=1.3,
    capsize=3, markersize=5.5
)

peak_row = v_sum.loc[v_sum["Eff_mean"].idxmax()]
ax2.annotate(
    f"Peak: {peak_row['Eff_mean']:.2f}% @ {peak_row['Voltage_V']:.2f} V",
    xy=(peak_row["Voltage_V"], peak_row["Eff_mean"]),
    xytext=(-18, -26), textcoords="offset points", ha="right",
    fontsize=9.5, fontweight="bold", color="#C0392B",
    arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.1),
)

ax2.set_xlabel("Charging Voltage, V (V)")
ax2.set_ylabel("Total Energy Efficiency, KE/PE (%)")
ax2.spines["left"].set_position(("outward", 6))
ax2.spines["bottom"].set_position(("outward", 6))
ax2.text(0.02, 0.96, "(b)", transform=ax2.transAxes, fontweight="bold", va="top")

plt.tight_layout(w_pad=2.5)
plt.savefig(FIGURE_DIR / "fig2_energy_scaling.png")

pos_file = PROCESSED_DIR / "1018_position.csv"
df_p = pd.read_csv(pos_file)
df_p.columns = df_p.columns.str.strip()
df_p["Position_mm"] = pd.to_numeric(df_p["Position_mm"], errors="coerce")
df_p["Skew_ms"] = pd.to_numeric(df_p["Skew_ms"], errors="coerce")
df_p = df_p.dropna(subset=["Position_mm", "Skew_ms"])
df_p = df_p[df_p["Skew_ms"] > 0].copy()

pe_fixed_J = 0.5 * CAPACITANCE_F * (VOLTAGE_FIXED_V**2)
df_p["Velocity_mps"] = SENSOR_SPACING_M / (df_p["Skew_ms"] * 1e-3)
df_p["Eff_pct"] = (0.5 * (MASS_1018_G * 1e-3) * (df_p["Velocity_mps"] ** 2) / pe_fixed_J) * 100.0

clean_p = filter_outliers(df_p, "Position_mm", "Eff_pct")

p_sum = (
    clean_p.groupby("Position_mm")
    .agg(
        N=("Eff_pct", "count"),
        Eff_mean=("Eff_pct", "mean"),
        Eff_sd=("Eff_pct", "std"),
        Vel_mean=("Velocity_mps", "mean"),
        Vel_sd=("Velocity_mps", "std"),
    )
    .reset_index()
    .sort_values("Position_mm")
)
p_sum["Eff_sem"] = p_sum["Eff_sd"] / np.sqrt(p_sum["N"])

fig, ax = plt.subplots(figsize=(7.0, 4.5))

ax.scatter(
    clean_p["Position_mm"],
    clean_p["Eff_pct"],
    color="#4A777A",
    alpha=0.30,
    s=26,
    edgecolors="none",
    label="Individual shots (N=5)",
)
ax.errorbar(
    p_sum["Position_mm"],
    p_sum["Eff_mean"],
    yerr=p_sum["Eff_sem"],
    fmt="-o",
    color="#111111",
    ecolor="#111111",
    elinewidth=1.4,
    capsize=3.5,
    markersize=5.5,
    label="Mean +/- 1 SEM",
)

best_p = p_sum.loc[p_sum["Eff_mean"].idxmax()]
ax.axvline(
    best_p["Position_mm"],
    color="#C0392B",
    linestyle=":",
    linewidth=1.3,
    alpha=0.8,
)
ax.annotate(
    f"Optimal: {best_p['Eff_mean']:.2f}% ({best_p['Vel_mean']:.2f} m/s) at"
    f" {best_p['Position_mm']:g} mm",
    xy=(best_p["Position_mm"], best_p["Eff_mean"]),
    xytext=(12, 8),
    textcoords="offset points",
    ha="left",
    fontsize=9.5,
    fontweight="bold",
    color="#C0392B",
)

ax.set_xlabel("Initial Projectile Position, x (mm)")
ax.set_ylabel("Total Energy Efficiency, KE/PE (%)")
ax.spines["left"].set_position(("outward", 6))
ax.spines["bottom"].set_position(("outward", 6))
ax.legend(loc="lower left")
plt.savefig(FIGURE_DIR / "fig3_position_optimization.png")


df_m = pd.read_csv(PROCESSED_DIR / "material.csv")
df_m.columns = df_m.columns.str.strip()
df_m["Material"] = df_m["Material"].astype(str).str.strip()
df_m["Skew_ms"] = pd.to_numeric(df_m["Skew_ms"], errors="coerce")
df_m = df_m.dropna(subset=["Material", "Skew_ms"])
df_m = df_m[df_m["Skew_ms"] > 0].copy()

df_m["Velocity_mps"] = SENSOR_SPACING_M / (df_m["Skew_ms"] * 1e-3)
df_m["Mass_kg"] = df_m["Material"].map(MASSES_G) * 1e-3
df_m = df_m.dropna(subset=["Mass_kg"])
df_m["KE_mJ"] = 0.5 * df_m["Mass_kg"] * (df_m["Velocity_mps"] ** 2) * 1e3

clean_m = filter_outliers(df_m, "Material", "Velocity_mps")
mat_order = [m for m in MASSES_G.keys() if m in clean_m["Material"].unique()]

m_sum = (
    clean_m.groupby("Material")
    .agg(
        N=("Velocity_mps", "count"),
        v_mean=("Velocity_mps", "mean"),
        v_sd=("Velocity_mps", "std"),
        ke_mean=("KE_mJ", "mean"),
        ke_sd=("KE_mJ", "std"),
    )
    .reindex(mat_order)
    .reset_index()
)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3))
x_pos = np.arange(len(mat_order))
rng = np.random.default_rng(42)
palette = ["#2B5C8F", "#1B9E77", "#D95F02"]

for ax, col, mean_col, sd_col, ylabel, unit in [
    (ax1, "Velocity_mps", "v_mean", "v_sd", "Launch Velocity, v (m/s)", "m/s"),
    (ax2, "KE_mJ", "ke_mean", "ke_sd", "Kinetic Energy, KE (mJ)", "mJ"),
]:
  for idx, mat in enumerate(mat_order):
    vals = clean_m[clean_m["Material"] == mat][col].values
    jitter = rng.uniform(-0.08, 0.08, size=len(vals))
    ax.scatter(
        np.full(len(vals), idx) + jitter, vals,
        color=palette[idx % len(palette)], alpha=0.35, s=28, edgecolors="none"
    )
    mean_v = m_sum.loc[idx, mean_col]
    sd_v = m_sum.loc[idx, sd_col]
    ax.errorbar(
        idx, mean_v, yerr=sd_v, fmt="o", color="#111111", ecolor="#111111",
        elinewidth=1.8, capsize=5, markersize=7, zorder=4
    )
    ax.text(
        idx + 0.14, mean_v, f"{mean_v:.2f} +/- {sd_v:.2f} {unit}",
        va="center", ha="left", fontsize=9.5, fontweight="bold", color="#111111"
    )

  ax.set_xticks(x_pos)
  ax.set_xticklabels([f"{m.capitalize()}\n({MASSES_G[m]} g)" for m in mat_order])
  ax.set_xlim(-0.4, len(mat_order) - 0.15)
  ax.set_ylabel(ylabel)
  ax.spines["left"].set_position(("outward", 6))
  ax.spines["bottom"].set_position(("outward", 6))

ax1.text(0.02, 0.96, "(a)", transform=ax1.transAxes, fontweight="bold", va="top")
ax2.text(0.02, 0.96, "(b)", transform=ax2.transAxes, fontweight="bold", va="top")

plt.tight_layout(w_pad=2.5)
plt.savefig(FIGURE_DIR / "fig4_material_comparison.png")
