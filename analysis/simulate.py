"""Run independent position and voltage sweeps and create simulation plots."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from coilgun_model import CoilgunModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROFILE = PROJECT_ROOT / "data" / "raw" / "1018_inductance_profile.csv"
DEFAULT_POSITION_DATA = PROJECT_ROOT / "data" / "processed" / "1018_position.csv"
DEFAULT_VOLTAGE_DATA = PROJECT_ROOT / "data" / "processed" / "1018_aligned_voltage.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "analysis" / "figures"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--position-data", type=Path, default=DEFAULT_POSITION_DATA)
    parser.add_argument("--voltage-data", type=Path, default=DEFAULT_VOLTAGE_DATA)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--resistance", type=float, default=2.0, help="Total series resistance (ohms)")
    parser.add_argument("--mass", type=float, default=0.43, help="Projectile mass (grams); notebook default is 0.43 g")
    parser.add_argument("--friction", type=float, default=0.1, help="Kinetic friction coefficient")
    parser.add_argument("--duration", type=float, default=0.050, help="Simulation window (seconds)")
    parser.add_argument("--sweep", choices=("both", "position"), default="both",
                        help="Run both sweeps (default) or only the position sweep")
    parser.add_argument(
        "--voltage-position-mm", type=float, default=28.5,
        help="Voltage-sweep initial position (mm; source notebook convention: +28.5)",
    )
    return parser.parse_args()


def remove_high_outliers(frame, group_column, value_column):
    def keep_group(group):
        q1, q3 = group.quantile([0.25, 0.75])
        spread = q3 - q1
        limit = q3 + 3.0 * spread if spread > 0 else np.inf
        return group <= limit

    return frame[frame.groupby(group_column)[value_column].transform(keep_group)].copy()


def measured_velocity(frame):
    frame = frame.copy()
    frame["Skew_ms"] = pd.to_numeric(frame["Skew_ms"], errors="coerce")
    frame = frame.dropna(subset=["Skew_ms"])
    frame = frame[frame["Skew_ms"] > 0].copy()
    frame["Velocity_m_s"] = 0.010 / (frame["Skew_ms"] * 1e-3)
    return frame


def summarize_experiment(frame, group_column):
    clean = remove_high_outliers(frame, group_column, "Velocity_m_s")
    return clean.groupby(group_column)["Velocity_m_s"].agg(["mean", "std", "count"]).reset_index()


def run_case(model, sweep, voltage, position_mm, duration_s):
    solution = model.launch(voltage, position_mm, duration_s=duration_s)
    final_velocity = float(solution.y[1, -1])
    capacitor_energy_j = 0.5 * model.capacitance_f * voltage**2
    kinetic_energy_j = 0.5 * model.projectile_mass_kg * final_velocity**2
    return {
        "Sweep": sweep,
        "Voltage_V": voltage,
        "Starting_Position_mm": position_mm,
        "Final_Position_mm": solution.y[0, -1] * 1e3,
        "Final_Velocity_m_s": final_velocity,
        "Final_Speed_m_s": abs(final_velocity),
        "Crossed_Barrel_Exit": solution.reached_exit,
        "Elapsed_Time_ms": solution.t[-1] * 1e3,
        "Capacitor_Energy_mJ": capacitor_energy_j * 1e3,
        "Projectile_Kinetic_Energy_mJ": kinetic_energy_j * 1e3,
        "Efficiency_pct": kinetic_energy_j / capacitor_energy_j * 100.0,
    }


def main():
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    model = CoilgunModel(
        resistance_ohm=args.resistance,
        projectile_mass_kg=args.mass * 1e-3,
        friction_coefficient=args.friction,
    )
    fit = model.fit_inductance_profile(args.profile)
    print(
        "Inductance fit: "
        f"Lmin={fit.minimum_h * 1e3:.4f} mH, "
        f"Lmax={fit.maximum_h * 1e3:.4f} mH, "
        f"c={fit.shape_per_m2:.2f} m^-2, "
        f"R²={fit.r_squared:.4f}, RMSE={fit.rmse_h * 1e3:.4f} mH"
    )

    positions_mm = np.linspace(-38.0, -22.0, 33)
    voltages_v = np.arange(19.0, 29.25, 0.25)
    position_records = [
        run_case(model, "position", 28.75, position, args.duration)
        for position in positions_mm
    ]
    voltage_records = [
        run_case(model, "voltage", voltage, args.voltage_position_mm, args.duration)
        for voltage in (voltages_v if args.sweep == "both" else [])
    ]
    results = pd.DataFrame.from_records(position_records + voltage_records)
    results.to_csv(args.output_dir / "simulation_sweeps.csv", index=False)
    print(
        f"Ran {len(position_records)} position cases and {len(voltage_records)} voltage cases "
        f"({len(results)} total; no replicate simulations)."
    )
    print(
        "Crossed the modeled barrel end in "
        f"{results['Crossed_Barrel_Exit'].sum()} of {len(results)} cases."
    )

    position_data = measured_velocity(pd.read_csv(args.position_data))
    position_data["Starting_Position_mm"] = (
        pd.to_numeric(position_data["Position_mm"], errors="coerce") - 35.0
    )
    position_data = position_data.dropna(subset=["Starting_Position_mm"])
    position_summary = summarize_experiment(position_data, "Starting_Position_mm")
    position_sim = results[results["Sweep"] == "position"].sort_values("Starting_Position_mm")

    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.errorbar(
        position_summary["Starting_Position_mm"], position_summary["mean"],
        yerr=position_summary["std"].fillna(0), fmt="o", capsize=4,
        color="#c43c39", label="Measured 1018 steel (mean ± 1 SD)",
    )
    ax.plot(
        position_sim["Starting_Position_mm"], position_sim["Final_Velocity_m_s"],
        "o-", color="#d62728", label=f"Simulation (m={args.mass:g} g)",
    )
    ax.set(xlabel="Initial Projectile Position $x_0$ (mm)", ylabel="Final Velocity (m/s)",
           title="Measured and Simulated Position Sweep")
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.output_dir / "simulation_position_sweep.png", dpi=250)
    plt.close(fig)

    if args.sweep == "position":
        print(f"Position-only sweep complete: {len(position_records)} launches at {args.mass:g} g.")
        print(f"Saved sweep data and position plot to {args.output_dir}")
        return

    voltage_sim = results[results["Sweep"] == "voltage"].sort_values("Voltage_V")
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.plot(
        voltage_sim["Voltage_V"], voltage_sim["Final_Velocity_m_s"],
        "o-", color="#c43c39", label=f"Model at x₀ = {args.voltage_position_mm:g} mm",
    )
    ax.set(xlabel="Initial Capacitor Voltage (V)", ylabel="Final Velocity after 50 ms (m/s)",
           title="Simulated Voltage Sweep")
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.output_dir / "simulation_voltage_sweep.png", dpi=250)
    plt.close(fig)

    fit = np.polyfit(voltage_sim["Capacitor_Energy_mJ"], voltage_sim["Projectile_Kinetic_Energy_mJ"], 1)
    predicted = np.polyval(fit, voltage_sim["Capacitor_Energy_mJ"])
    ss_res = float(np.sum((voltage_sim["Projectile_Kinetic_Energy_mJ"] - predicted) ** 2))
    ss_total = float(np.sum((voltage_sim["Projectile_Kinetic_Energy_mJ"] - voltage_sim["Projectile_Kinetic_Energy_mJ"].mean()) ** 2))
    r_squared = 1.0 - ss_res / ss_total if ss_total else 1.0
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.scatter(
        voltage_sim["Capacitor_Energy_mJ"], voltage_sim["Projectile_Kinetic_Energy_mJ"],
        color="#4a777a", alpha=0.75, label="Simulation runs",
    )
    energy_line = np.linspace(voltage_sim["Capacitor_Energy_mJ"].min(), voltage_sim["Capacitor_Energy_mJ"].max(), 100)
    ax.plot(energy_line, np.polyval(fit, energy_line), "k--",
            label=f"Linear fit: {fit[0] * 100:.2f}% slope, R² = {r_squared:.3f}")
    ax.set(xlabel="Initial Capacitor Energy (mJ)", ylabel="Final Projectile Kinetic Energy (mJ)",
           title="Simulated Kinetic Energy vs. Capacitor Energy")
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.output_dir / "simulation_ke_vs_pe_efficiency.png", dpi=250)
    plt.close(fig)

    print(f"Voltage-sweep fit: {fit[0] * 100:.3f}% energy slope, R²={r_squared:.4f}.")

    # Reproduce the trajectory/settling analysis from the notebook's separate
    # launch cell (R=1.47 ohm, 0.43 g, 28.75 V, x0=-28 mm).
    trajectory_model = CoilgunModel(
        resistance_ohm=1.47,
        projectile_mass_kg=0.43e-3,
        friction_coefficient=args.friction,
    )
    trajectory_model.fit_inductance_profile(args.profile)
    trajectory = trajectory_model.launch(28.75, -28.0, duration_s=args.duration)
    times = trajectory.t
    velocities = trajectory.y[1]
    peak_index = int(np.argmax(velocities))
    t_peak = times[peak_index]
    peak_velocity = velocities[peak_index]
    final_velocity = velocities[-1]
    tolerance = 0.01 * abs(final_velocity)
    after_peak = np.arange(peak_index, len(velocities))
    settled = after_peak[np.abs(velocities[after_peak] - final_velocity) <= tolerance]
    settled_index = int(settled[0]) if len(settled) else len(times) - 1
    t_settled = times[settled_index]
    settled_velocity = velocities[settled_index]
    mass_kg = trajectory_model.projectile_mass_kg
    ke_peak = 0.5 * mass_kg * peak_velocity**2
    ke_settled = 0.5 * mass_kg * settled_velocity**2

    fig, ax = plt.subplots(figsize=(9.0, 5.4))
    ax.plot(times, velocities, color="#0284c7", linewidth=2.5, label="Velocity profile")
    ax.axvline(t_peak, color="#e11d48", linestyle="--", label=f"Peak: {peak_velocity:.2f} m/s")
    ax.axvline(t_settled, color="#16a34a", linestyle="--", label=f"Settled: {settled_velocity:.2f} m/s")
    ax.scatter([t_peak, t_settled], [peak_velocity, settled_velocity], color=["#e11d48", "#16a34a"], zorder=3)
    metrics = (
        f"$\\Delta t$ = {(t_settled - t_peak) * 1e3:.2f} ms\n"
        f"$KE_0$ = {ke_peak * 1e3:.2f} mJ\n"
        f"$KE_1$ = {ke_settled * 1e3:.2f} mJ\n"
        f"$\\Delta KE$ = {(ke_settled - ke_peak) * 1e3:.2f} mJ"
    )
    ax.text(
        0.98, 0.95, metrics, transform=ax.transAxes, ha="right", va="top",
        bbox={"boxstyle": "round,pad=0.5", "facecolor": "#f8fafc", "edgecolor": "#cbd5e1"},
    )
    ax.set(xlabel="Time (s)", ylabel="Velocity (m/s)", title="Modeled Projectile Velocity and Pullback")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.output_dir / "simulation_velocity_dynamics.png", dpi=250)
    plt.close(fig)
    print(
        f"Trajectory case (R=1.47 Ω, m=0.43 g, V=28.75 V, x₀=−28 mm): "
        f"peak {peak_velocity:.3f} m/s at {t_peak * 1e3:.2f} ms, "
        f"final {final_velocity:.3f} m/s at {args.duration * 1e3:.1f} ms, "
        f"ΔKE={((ke_settled - ke_peak) * 1e3):.3f} mJ."
    )
    print(f"Saved sweep data and plots to {args.output_dir}")


if __name__ == "__main__":
    main()
