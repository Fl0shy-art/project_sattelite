"""Tests du graphique orbital généré."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lunar_power.config import SimulationConfig
from lunar_power.plot import write_orbit_plot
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


if __name__ == "__main__":
    unittest.main()
