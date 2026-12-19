"""Single-stage LEMA lumped circuit and projectile model."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import curve_fit


@dataclass(frozen=True)
class InductanceFit:
    minimum_h: float
    maximum_h: float
    shape_per_m2: float
    center_m: float
    r_squared: float
    rmse_h: float


class CoilgunModel:
    """Integrate the coupled capacitor, coil, and projectile equations.

    Position is measured from the solenoid center: negative values are on the
    loading side, and positive values are toward the barrel exit.
    """

    def __init__(
        self,
        *,
        capacitance_f=2200e-6,
        resistance_ohm=2.0,
        projectile_mass_kg=0.43e-3,
        friction_coefficient=0.1,
        gravity_m_s2=9.81,
        switch_drop_v=0.6,
        barrel_length_m=0.100,
    ):
        self.capacitance_f = capacitance_f
        self.resistance_ohm = resistance_ohm
        self.projectile_mass_kg = projectile_mass_kg
        self.friction_coefficient = friction_coefficient
        self.gravity_m_s2 = gravity_m_s2
        self.switch_drop_v = switch_drop_v
        self.barrel_length_m = barrel_length_m
        self.fit = None

    def fit_inductance_profile(self, filepath: Path) -> InductanceFit:
        """Fit a centered Gaussian to two-column position (mm), inductance (mH) data."""
        data = np.loadtxt(filepath, delimiter=",", skiprows=1)
        if data.ndim != 2 or data.shape[1] < 2 or data.shape[0] < 4:
            raise ValueError(f"Expected at least four position/inductance rows in {filepath}")

        position_m = data[:, 0] * 1e-3
        inductance_h = data[:, 1] * 1e-3
        minimum_guess = float(np.min(inductance_h))
        delta_guess = float(np.max(inductance_h) - minimum_guess)
        center_guess = float(position_m[np.argmax(inductance_h)])

        def gaussian(x, minimum, delta, shape, center):
            return minimum + delta * np.exp(-0.5 * shape * (x - center) ** 2)

        params, _ = curve_fit(
            gaussian,
            position_m,
            inductance_h,
            p0=(minimum_guess, delta_guess, 1000.0, center_guess),
            bounds=((0.0, 0.0, 1.0, position_m.min() - 0.1),
                    (np.inf, np.inf, 1e7, position_m.max() + 0.1)),
            maxfev=20000,
        )
        minimum, delta, shape, center = (float(value) for value in params)
        predicted = gaussian(position_m, *params)
        residual = inductance_h - predicted
        ss_total = float(np.sum((inductance_h - np.mean(inductance_h)) ** 2))
        r_squared = 1.0 - float(np.sum(residual**2)) / ss_total if ss_total else 1.0
        rmse = float(np.sqrt(np.mean(residual**2)))
        self.fit = InductanceFit(
            minimum_h=minimum,
            maximum_h=minimum + delta,
            shape_per_m2=shape,
            center_m=center,
            r_squared=r_squared,
            rmse_h=rmse,
        )
        return self.fit

    def inductance_and_gradient(self, x_m):
        if self.fit is None:
            raise RuntimeError("Fit the measured inductance profile before simulating.")
        # The fit center is subtracted from the measured profile before fitting
        # the centered model, so simulation positions are relative to x = 0.
        relative_x = x_m
        delta = self.fit.maximum_h - self.fit.minimum_h
        exponential = np.exp(-0.5 * self.fit.shape_per_m2 * relative_x**2)
        inductance = self.fit.minimum_h + delta * exponential
        gradient = -self.fit.shape_per_m2 * relative_x * delta * exponential
        return inductance, gradient

    def _derivatives(self, _time_s, state):
        x_m, velocity_m_s, charge_c, current_a = state
        inductance, gradient = self.inductance_and_gradient(x_m)

        # Preserve the source notebook's Coulomb-friction term. Its original
        # barrel cutoff is effectively outside the simulated coordinate range,
        # so friction acts throughout the 50 ms integration window.
        sign_v = np.sign(velocity_m_s) if abs(velocity_m_s) > 1e-6 else 0.0
        friction = (
            sign_v
            * self.projectile_mass_kg
            * self.gravity_m_s2
            * self.friction_coefficient
        )

        acceleration = (
            0.5 * gradient * current_a**2 - friction
        ) / self.projectile_mass_kg
        charge_rate = -current_a
        current_rate = (
            charge_c / self.capacitance_f
            - current_a * self.resistance_ohm
            - gradient * velocity_m_s * current_a
            - self.switch_drop_v
        ) / inductance
        return velocity_m_s, acceleration, charge_rate, current_rate

    def launch(self, initial_voltage_v, initial_position_mm, *, duration_s=0.050, t_eval_pts=2000):
        """Simulate a launch; stop at the positive barrel end or duration limit."""
        initial_position_m = initial_position_mm * 1e-3
        initial_state = [initial_position_m, 0.0, self.capacitance_f * initial_voltage_v, 0.0]
        # The source notebook launches from either side of the solenoid.
        # Track the corresponding barrel end, but keep integrating to duration_s
        # so the reported final state preserves its original 50 ms convention.
        exit_direction = 1 if initial_position_mm < 0 else -1
        barrel_exit_m = exit_direction * self.barrel_length_m / 2

        def barrel_exit(_time_s, state):
            return state[0] - barrel_exit_m

        barrel_exit.terminal = False
        barrel_exit.direction = exit_direction
        solution = solve_ivp(
            self._derivatives,
            (0.0, duration_s),
            initial_state,
            events=barrel_exit,
            t_eval=np.linspace(0.0, duration_s, t_eval_pts),
        )
        solution.reached_exit = bool(solution.t_events[0].size)
        return solution
