# LEMA: Linear Electromagnetic Mass Accelerator

This repository documents the design, modeling, construction, and experimental evaluation of a single-stage, reluctance-based linear electromagnetic mass accelerator (LEMA), commonly called a coilgun. The project combines a capacitor-discharge circuit, a 3D-printed barrel and projectile, optical velocity measurement, numerical simulation, and parameter sweeps.

The accompanying paper is [Optimization and Parameters of Single-Stage Electromagnetic Acceleration](docs/final_paper.pdf). Its LaTeX source and the figures used by the paper are in [`docs/latex_source/`](docs/latex_source/); the original Overleaf download is preserved at [`docs/LaTeX_source.zip`](docs/LaTeX_source.zip).

## Project at a glance

- **Launcher:** single-stage reluctance accelerator with a hand-wound solenoid and a 3D-printed, 10 cm barrel.
- **Discharge circuit:** 2200 µF capacitor, SCR switching, and a flyback path; tested charge voltages span 19.25–29 V.
- **Velocity measurement:** a dual photogate and signal-conditioning circuit measure projectile transit time.
- **Model:** coupled circuit and projectile equations are integrated numerically, with measured inductance as a function of projectile position.
- **Experimental program:** 605 launches across voltage, starting-position, and material sweeps.

At 28.75 V, the 4 mm × 28 mm 1018 low-carbon-steel rod produced the greatest kinetic energy among the three tested projectile types. The lighter laminated-steel projectile reached a higher speed, while the stainless-steel sphere performed poorly. The voltage and position sweeps also show that launch conditions matter: the most effective starting location is offset from the coil center. See the paper and figures below for the full comparisons and definitions.

## Design and electronics

The CAD render shows the barrel itself (not including stands or photogate holders). The schematics show the capacitor discharge and photogate signal-conditioning circuits. Note that the details of the design are discussed in the paper.

<a href="docs/latex_source/canvas.png"><img src="docs/latex_source/canvas.png" width="420" alt="CAD render of the 3D-printed LEMA barrel assembly"></a>

<details>
<summary>Circuit schematics</summary>

<a href="docs/latex_source/assets/schematics/g933.svg"><img src="docs/latex_source/assets/schematics/g933.svg" width="360" alt="Capacitor discharge circuit schematic"></a>
<a href="docs/latex_source/assets/schematics/render.svg"><img src="docs/latex_source/assets/schematics/render.svg" width="360" alt="Photogate emitter, receiver, and signal-conditioning schematic"></a>

</details>

## Selected results

### Starting position

The measured position sweep shows how initial projectile placement affects velocity. The peak in this plotted sweep is near −31 mm using the paper's position convention.

![Measured 1018 steel position sweep](docs/latex_source/assets/results/position_sweep_readable.png)

### Voltage and energy

For aligned 1018 steel trials, projectile kinetic energy increases with capacitor energy over the tested range. The plotted linear fit has a slope of about 2.63% and an R² of 0.974; this is the fit across the plotted voltage sweep, not the best efficiency found when varying initial position.

![Measured voltage sweep: projectile kinetic energy versus capacitor potential energy](docs/latex_source/assets/results/voltage_sweep.png)

### Projectile material

At 28.75 V and the aligned starting position, the laminated projectile reached the highest speed, while 1018 steel delivered the greatest kinetic energy because of its greater mass. The plotted comparison reports mean values and individual captures.

![Velocity, kinetic energy, and efficiency comparison by projectile material](docs/latex_source/assets/results/materials.png)

## Repository guide

| Path | Contents |
| --- | --- |
| [`hardware/discharge/`](hardware/discharge/) | Capacitor-discharge circuit schematic and board files |
| [`hardware/photogates/`](hardware/photogates/) | Photogate schematic and board files |
| [`prints/`](prints/) | 3D-printable barrel, stand, and photogate holder models |
| [`design_itterations/`](design_itterations/) | Earlier hardware and circuit design iterations |
| [`data/raw/`](data/raw/) | Experimental captures and raw inductance profile |
| [`data/processed/`](data/processed/) | Combined and processed experiment data |
| [`processing/`](processing/) | Scripts that combine raw voltage, position, and material sweeps |
| [`analysis/`](analysis/) | Analysis notebook, plotting script, and summary-table script |
| [`analysis/coilgun_model.py`](analysis/coilgun_model.py) | Coupled circuit and projectile simulation model |
| [`analysis/simulate.py`](analysis/simulate.py) | Voltage/position sweeps and model-versus-measurement plots |
| [`aquisition/`](aquisition/) | Oscilloscope-based data acquisition interface |
| [`docs/`](docs/) | Final paper, project information, and paper source |

## Running the Python tools

From the repository root (or by invoking `run.py` by its absolute path), run commands with Python. Scripts resolve inputs and outputs from the repository location, so they do not depend on the shell's current directory.

```bash
python run.py prepare  # Rebuild the combined CSV files in data/processed/
python run.py plots    # Write figures to analysis/figures/
python run.py simulate # Run independent position and voltage sweeps
python run.py table    # Print the Typst results table
```

`prepare` combines the raw voltage, position, and material captures, then rebuilds `complete_data.csv`. It overwrites these derived CSVs in `data/processed/`. Plotting and table generation require pandas, NumPy, and Matplotlib. For live acquisition, connect to the oscilloscope and install PyVISA with the PyVISA-py backend, then run (omit `capture.csv` to use the default filename):

```bash
python run.py acquire capture.csv --scope-ip 10.42.0.64
```

Acquisition saves a relative output filename under `data/raw/` by default; an absolute path is accepted as well. The default output is `data/raw/skew_log.csv`.

## Simulation model

The simulator in [`analysis/coilgun_model.py`](analysis/coilgun_model.py) loads the measured 1018-steel inductance profile from `data/raw/1018_inductance_profile.csv` and fits a centered Gaussian, `L(x) = Lmin + (Lmax − Lmin) exp(−c(x − xc)² / 2)`. An example measured profile is shown below:

![Measured profile](docs/latex_source/assets/results/profile.png)

It integrates the coupled state \((x,v,Q,I)\): projectile motion uses the reluctance force \(F=\tfrac12 I^2\,dL/dx\) and Coulomb friction, while the circuit equation includes capacitor discharge, series resistance,  motional EMF losses, and a fixed switch voltage drop. Integration continues to the configured time limit; barrel exit is recorded as an event.

`python run.py simulate` reproduces the two independent parameter sweeps: 33 starting positions from −38 to −22 mm in 0.5 mm increments at 28.75 V, and 41 voltages from 19 to 29 V in 0.25 V increments at a fixed position. That is 74 model launches total, with no replicate runs. Defaults are as follows: 0.43 g projectile, 2200 µF capacitor, 2 Ω total resistance, friction coefficient 0.1, and a 50 ms integration window. The voltage sweep uses **+28.5 mm** to match what was tested in physical experiments; change this with `--voltage-position-mm` to explore another coordinate.

The position sweep plots are signed final velocity. The voltage sweep also produces kinetic energy versus initial capacitor energy and a linear-fit slope/R². The CSV records each sweep's signed endpoint velocity, speed, endpoint position, and whether it crossed the modeled barrel end.

### Simulation comparisons in the paper

The paper's simulation comparisons are the two figures below. The 33-point position sweep peaks at 6.007 m/s at −28.5 mm. The simulated energy comparison has a fitted slope of 1.258% and $R^2=0.962$. These are simulation results, separate from the measured sweeps shown earlier.

![Simulation position sweep included in the paper](docs/latex_source/assets/results/simulation_position.png)

![Simulation energy comparison included in the paper](docs/latex_source/assets/results/voltage_simulation.png)

To reproduce and check only the position sweep without rerunning voltage cases:

```bash
python run.py simulate --sweep position --mass 0.43 --output-dir analysis/figures/position_check
```

The generated curve matches the paper's simulation position plot, including its 6.007 m/s peak at −28.5 mm.

To change projectile mass, circuit resistance, friction coefficient, duration, voltage-sweep position, or output directory:

```bash
python run.py simulate --resistance 1.8 --friction 0.08 --voltage-position-mm -28.5
```

The simulations here use a 0.43 g mass while the highlighted position data are for 1018 steel. That mass is not the same as the 4.31 g 1018 rod described in the paper, so it is not a matched-material validation. Set `--mass 4.31` to model that rod; the result will differ substantially. Also, the included simulation results report the state at 50 ms, not at barrel exit. The exit event is recorded in the CSV at the point of the photogates, so the 50 ms velocity referenced in simulation should not be read as muzzle velocity.

The model is a simplified prediction, not a circuit-level reproduction of every component. It uses a Gaussian fit, constant resistance and switch drop, and a basic Coulomb-friction force throughout the integration window. It omits magnetic saturation, temperature-dependent parameters, and detailed switching/flyback behavior. The simulation is useful for exploring trends and potential optimizations, with these assumptions kept in mind, although they shouldn't be used to obtain true velocities. Python dependencies for data analysis and simulation are listed in [`requirements.txt`](requirements.txt); live acquisition additionally requires PyVISA and the PyVISA-py backend.

## Paper and source figures

The paper describes the physical design, circuit operation, simulation assumptions, data-acquisition approach, results, and measurement uncertainty. The LaTeX document is [`docs/latex_source/Optica-template.tex`](docs/latex_source/Optica-template.tex). Its referenced figures have been kept alongside it; unused image files from the Overleaf export were removed. Results shown above are the figures included in that source tree.

## Notes

- This repository is the project record, not a step-by-step build guide. Consult the paper and hardware files for component and design details.
- Reported efficiency depends on the projectile mass, capacitor energy, and initial position. The paper distinguishes the aligned voltage sweep from the position sweep; their peak values should not be conflated.
- The paper discusses limitations including friction in the printed barrel and uncertainty in projectile mass and photogate spacing.
