"""Tests de classement des solutions de constellation."""

from __future__ import annotations

import unittest

import numpy as np

from lunar_power.config import SimulationConfig
from lunar_power.economics import top_satellite_solutions
from lunar_power.efficiency import SatelliteCountStudy


class SatelliteSolutionTests(unittest.TestCase):
    """Vérifie le coût et le rendement minimal des constellations proposées."""

    def setUp(self) -> None:
        self.config = SimulationConfig(base_load_kw=200.0)
        counts = np.arange(1, 9, dtype=np.int64)
        minimum_power = counts.astype(np.float64) * 110.0
        self.study = SatelliteCountStudy(
            efficiencies_percent=np.arange(1, 101, dtype=np.int64),
            minimum_satellite_count=np.zeros(100, dtype=np.int64),
            tested_satellite_count=counts,
            minimum_active_satellites=counts,
            average_active_satellites=counts.astype(np.float64),
            maximum_active_satellites=counts,
            minimum_power_at_full_efficiency_kw=minimum_power,
            average_power_at_full_efficiency_kw=minimum_power * 1.2,
            maximum_power_at_full_efficiency_kw=minimum_power * 1.5,
            load_coverage_at_configured_efficiency_percent=np.zeros(
                8,
                dtype=np.float64,
            ),
        )

    def test_top_solutions_rank_by_price_and_minimum_feasible_efficiency(self) -> None:
        solutions = top_satellite_solutions(self.study, self.config)

        self.assertEqual(
            [solution.satellite_count for solution in solutions],
            [2, 3, 4, 5, 6],
        )
        self.assertEqual(
            [solution.total_price for solution in solutions],
            [
                6_000_000_000,
                9_000_000_000,
                12_000_000_000,
                15_000_000_000,
                18_000_000_000,
            ],
        )
        for solution in solutions:
            self.assertGreaterEqual(solution.minimum_power_kw, 200.0)
            full_efficiency_minimum = (
                solution.minimum_power_kw
                / (solution.efficiency_percent / 100.0)
            )
            self.assertLess(
                full_efficiency_minimum
                * (solution.efficiency_percent - 1)
                / 100.0,
                200.0,
            )

    def test_returns_no_solutions_when_load_cannot_be_met(self) -> None:
        config = SimulationConfig(base_load_kw=10_000.0)

        self.assertEqual(top_satellite_solutions(self.study, config), ())

    def test_limit_must_be_positive(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive"):
            top_satellite_solutions(self.study, self.config, limit=0)


if __name__ == "__main__":
    unittest.main()
