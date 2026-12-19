"""Convenience commands for the LEMA data-processing and analysis scripts."""

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def run_script(relative_path, *args):
    script = PROJECT_ROOT / relative_path
    subprocess.run([sys.executable, str(script), *args], cwd=PROJECT_ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description="Run LEMA processing and analysis tools.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare", help="Combine raw voltage, position, and material data")
    commands.add_parser("plots", help="Generate analysis plots in analysis/figures/")
    commands.add_parser("table", help="Print the Typst results table")
    simulate = commands.add_parser("simulate", help="Run the model sweep and create model/experiment plots")
    simulate.add_argument("--resistance", type=float, default=2.0)
    simulate.add_argument("--mass", type=float, default=0.43, help="Projectile mass in grams (notebook default)")
    simulate.add_argument("--friction", type=float, default=0.1)
    simulate.add_argument("--duration", type=float, default=0.050, help="Maximum time per launch in seconds")
    simulate.add_argument("--sweep", choices=("both", "position"), default="both")
    simulate.add_argument("--voltage-position-mm", type=float, default=28.5)
    simulate.add_argument("--output-dir", default="analysis/figures")
    acquire = commands.add_parser("acquire", help="Log photogate measurements from the oscilloscope")
    acquire.add_argument("filename", nargs="?", default="skew_log.csv")
    acquire.add_argument("--scope-ip", default="10.42.0.64")
    args = parser.parse_args()

    if args.command == "prepare":
        for script in (
            "processing/concatenate_volt.py",
            "processing/concatenate_pos.py",
            "processing/concatenate_mat.py",
            "processing/concatenate_full.py",
        ):
            run_script(script)
    elif args.command == "plots":
        run_script("analysis/plots.py")
    elif args.command == "table":
        run_script("analysis/table.py")
    elif args.command == "simulate":
        run_script(
            "analysis/simulate.py",
            "--resistance", str(args.resistance),
            "--mass", str(args.mass),
            "--friction", str(args.friction),
            "--duration", str(args.duration),
            "--sweep", args.sweep,
            "--voltage-position-mm", str(args.voltage_position_mm),
            "--output-dir", args.output_dir,
        )
    elif args.command == "acquire":
        run_script("aquisition/interface.py", args.filename, "--scope-ip", args.scope_ip)


if __name__ == "__main__":
    main()
