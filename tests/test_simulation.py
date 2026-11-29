"""Tests de cohérence pour le modèle de simulation."""

from __future__ import annotations

import math
import unittest

import numpy as np

from lunar_power.config import MOON_RADIUS_M, SimulationConfig, satellite_orbits
from lunar_power.efficiency import study_efficiency, study_satellite_counts
from lunar_power.simulation import simulate


class SimulationTests(unittest.TestCase):
    """Valide les invariants physiques et les balayages paramétriques."""

    def setUp(self) -> None:
        self.config = SimulationConfig(duration_days=1, time_step_seconds=600)
        self.result = simulate(self.config)

    def test_positions_stay_on_the_configured_circular_orbit(self) -> None:
        expected_radius = MOON_RADIUS_M + self.config.altitude_m
        radii = np.linalg.norm(self.result.positions_m, axis=2)
        np.testing.assert_allclose(radii, expected_radius, rtol=1e-12)

    def test_power_is_zero_unless_a_satellite_is_lit_and_visible(self) -> None:
        self.assertTrue(
            np.all(self.result.power_by_satellite_kw[~self.result.active] == 0)
        )
        np.testing.assert_allclose(
            self.result.power_by_satellite_kw,
            self.result.power_by_satellite_at_full_efficiency_kw
            * self.config.system_efficiency,
        )
        self.assertGreater(
            self.result.total_power_kw.max(),
            self.config.panel_rated_power_kw,
        )

    def test_cumulative_energy_matches_sampled_power(self) -> None:
        expected_energy = np.sum(
            (self.result.total_power_kw[:-1] + self.result.total_power_kw[1:])
            * 0.5
            * np.diff(self.result.times_seconds)
            / 3_600
        )
        self.assertAlmostEqual(
            self.result.cumulative_energy_kwh[-1],
            float(expected_energy),
        )
        self.assertTrue(np.all(np.diff(self.result.cumulative_energy_kwh) >= 0))

    def test_constant_base_load_energy_and_power_balance(self) -> None:
        np.testing.assert_array_equal(
            self.result.consumption_power_kw,
            np.full_like(self.result.times_seconds, self.config.base_load_kw),
        )
        self.assertAlmostEqual(
            self.result.cumulative_consumed_energy_kwh[-1],
            self.config.base_load_kw * 24,
        )
        np.testing.assert_allclose(
            self.result.net_power_kw,
            self.result.total_power_kw - self.config.base_load_kw,
        )
        np.testing.assert_array_equal(
            self.result.unmet_power_kw,
            np.maximum(-self.result.net_power_kw, 0),
        )

    def test_duration_must_be_divisible_by_time_step(self) -> None:
        with self.assertRaisesRegex(ValueError, "divisible"):
            SimulationConfig(duration_days=1, time_step_seconds=700)

    def test_base_load_must_be_positive(self) -> None:
        with self.assertRaisesRegex(ValueError, "consommation"):
            SimulationConfig(base_load_kw=0)

    def test_non_finite_physical_parameters_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "valeur finie"):
            SimulationConfig(altitude_m=float("nan"))

    def test_satellite_price_uses_mass_and_launch_rate(self) -> None:
        self.assertEqual(self.config.satellite_unit_price, 3_000_000_000.0)
        self.assertEqual(self.result.unit_price_satellite, 3_000_000_000.0)

    def test_simulation_accepts_a_variable_satellite_count(self) -> None:
        config = SimulationConfig(
            duration_days=1,
            time_step_seconds=600,
            satellite_count=3,
        )
        result = simulate(config)

        self.assertEqual(result.positions_m.shape, (145, 3, 3))
        self.assertEqual(result.power_by_satellite_kw.shape, (145, 3))

    def test_eight_satellite_layout_preserves_the_original_phases(self) -> None:
        expected = (
            (0.0, 0.0),
            (0.0, math.pi / 2),
            (0.0, math.pi),
            (0.0, 3 * math.pi / 2),
            (math.pi / 2, math.pi / 4),
            (math.pi / 2, 3 * math.pi / 4),
            (math.pi / 2, 5 * math.pi / 4),
            (math.pi / 2, 7 * math.pi / 4),
        )

        np.testing.assert_allclose(satellite_orbits(8), expected)

    def test_efficiency_sweep_covers_one_to_one_hundred_percent(self) -> None:
        study = study_efficiency(self.result, self.config)

        np.testing.assert_array_equal(study.efficiencies_percent, np.arange(1, 101))
        self.assertTrue(np.all(np.diff(study.minimum_power_kw) >= 0))
        self.assertTrue(np.all(np.diff(study.total_energy_kwh) >= 0))
        self.assertIsNotNone(study.optimal_efficiency_percent)
        optimal_index = study.optimal_efficiency_percent - 1
        self.assertTrue(study.load_met_continuously[optimal_index])
        if optimal_index > 0:
            self.assertFalse(study.load_met_continuously[optimal_index - 1])

    def test_satellite_count_study_finds_minimums_by_efficiency(self) -> None:
        study = study_satellite_counts(self.config, maximum_satellites=12)

        self.assertEqual(study.efficiencies_percent[99], 100)
        minimum_count = int(study.minimum_satellite_count[99])
        self.assertGreater(minimum_count, 0)
        minimum_power = study.minimum_power_at_full_efficiency_kw[
            minimum_count - 1
        ]
        self.assertGreaterEqual(minimum_power, self.config.base_load_kw)
        if minimum_count > 1:
            previous_count_minimum_power = study.minimum_power_at_full_efficiency_kw[
                minimum_count - 2
            ]
            self.assertLess(
                previous_count_minimum_power,
                self.config.base_load_kw,
            )
        self.assertEqual(
            len(study.tested_satellite_count),
            int(study.tested_satellite_count[-1]),
        )

    def test_full_mission_requires_ten_percent_for_continuous_base_load(self) -> None:
        config = SimulationConfig()
        study = study_efficiency(simulate(config), config)

        self.assertAlmostEqual(study.minimum_required_percent, 79.359, places=2)
        self.assertEqual(study.optimal_efficiency_percent, 80)
        self.assertFalse(study.load_met_continuously[78])
        self.assertTrue(study.load_met_continuously[79])


if __name__ == "__main__":
    unittest.main()
