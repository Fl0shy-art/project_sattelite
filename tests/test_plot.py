"""Tests du graphique orbital généré."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lunar_power.config import SimulationConfig
from lunar_power.economics import SatelliteSolution
from lunar_power.plot import write_orbit_plot, write_top_solutions_plot
from lunar_power.simulation import simulate


class OrbitPlotTests(unittest.TestCase):
    """Vérifie que la vue 3D de la constellation peut être générée."""

    def test_orbit_plot_is_written(self) -> None:
        config = SimulationConfig(
            duration_days=1,
            time_step_seconds=3_600,
            satellite_count=3,
        )
        result = simulate(config)

        with TemporaryDirectory() as temporary_directory:
            plot_path = Path(temporary_directory) / "orbites_3d.png"
            write_orbit_plot(result, config, plot_path)

            self.assertTrue(plot_path.is_file())
            self.assertGreater(plot_path.stat().st_size, 0)

    def test_top_solutions_plot_is_written(self) -> None:
        solutions = (
            SatelliteSolution(
                satellite_count=2,
                efficiency_percent=80,
                unit_price=3_000_000_000.0,
                total_price=6_000_000_000.0,
                minimum_power_kw=200.0,
                average_power_kw=250.0,
                maximum_power_kw=300.0,
            ),
        )
        with TemporaryDirectory() as temporary_directory:
            plot_path = Path(temporary_directory) / "top_5_solutions.png"
            write_top_solutions_plot(solutions, plot_path)

            self.assertTrue(plot_path.is_file())
            self.assertGreater(plot_path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
