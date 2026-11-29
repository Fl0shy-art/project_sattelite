"""Tests de l'export des séries de simulation dans le classeur Excel."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from openpyxl import load_workbook

from lunar_power.config import SimulationConfig
from lunar_power.economics import SatelliteSolution
from lunar_power.efficiency import study_efficiency, study_satellite_counts
from lunar_power.excel import write_workbook
from lunar_power.simulation import simulate


class ExcelExportTests(unittest.TestCase):
    """Vérifie les données du suivi par satellite à 20 minutes."""

    def test_detail_sheet_groups_energy_and_positions_in_twenty_minute_rows(
        self,
    ) -> None:
        config = SimulationConfig(
            duration_days=1,
            time_step_seconds=800,
            satellite_count=2,
        )
        result = simulate(config)
        efficiency_study = study_efficiency(result, config)
        satellite_count_study = study_satellite_counts(
            config,
            maximum_satellites=2,
        )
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
            workbook_path = Path(temporary_directory) / "simulation.xlsx"
            write_workbook(
                result,
                config,
                efficiency_study,
                satellite_count_study,
                workbook_path,
                solutions,
            )
            workbook = load_workbook(workbook_path, read_only=True, data_only=True)
            detail_sheet = workbook["Détail 20 min"]
            headers = next(detail_sheet.iter_rows(values_only=True))
            first_data_row = next(
                detail_sheet.iter_rows(min_row=2, max_row=2, values_only=True)
            )
            last_data_row = next(
                detail_sheet.iter_rows(
                    min_row=detail_sheet.max_row,
                    max_row=detail_sheet.max_row,
                    values_only=True,
                )
            )

            self.assertEqual(detail_sheet.max_row, 73)
            self.assertEqual(first_data_row[0:2], (1, "00:20"))
            self.assertEqual(last_data_row[0:2], (1, "24:00"))

            columns = {header: index for index, header in enumerate(headers)}
            self.assertEqual(
                first_data_row[columns["Satellites actifs (fin)"]],
                int(result.active[1].sum()),
            )
            self.assertEqual(
                first_data_row[columns["Sat 1 Actif à la fin"]],
                bool(result.active[1, 0]),
            )
            active_satellites = np.flatnonzero(result.active[1])
            if active_satellites.size:
                principal_satellite = max(
                    active_satellites,
                    key=lambda index: result.elevations_deg[1, index],
                )
                self.assertEqual(
                    first_data_row[columns["Satellite principal"]],
                    f"Sat {principal_satellite + 1}",
                )
                self.assertAlmostEqual(
                    first_data_row[
                        columns["Inclinaison PV conseillée (°)"]
                    ],
                    90.0 - result.elevations_deg[1, principal_satellite],
                )
            for coordinate_index, axis in enumerate(("X", "Y", "Z")):
                self.assertAlmostEqual(
                    first_data_row[columns[f"Sat 1 {axis} (km)"]],
                    np.interp(
                        1_200,
                        result.times_seconds,
                        result.positions_m[:, 0, coordinate_index],
                    )
                    / 1_000,
                )
            self.assertAlmostEqual(
                first_data_row[columns["Sat 1 Élévation (°)"]],
                result.elevations_deg[1, 0],
            )
            self.assertAlmostEqual(
                first_data_row[columns["Sat 1 Azimut (°)"]],
                result.azimuths_deg[1, 0],
            )
            self.assertAlmostEqual(
                first_data_row[
                    columns["Sat 1 Énergie envoyée pendant 20 min (kWh)"]
                ],
                np.interp(
                    1_200,
                    result.times_seconds,
                    result.cumulative_energy_by_satellite_kwh[:, 0],
                ),
            )

            self.assertEqual(
                workbook["Satellites"].max_row,
                len(result.times_seconds) + 1,
            )
            solutions_sheet = workbook["Top 5 solutions"]
            solution_row = next(
                solutions_sheet.iter_rows(min_row=2, max_row=2, values_only=True)
            )
            self.assertEqual(
                solution_row[1:5],
                (2, 80, 3_000_000_000, 6_000_000_000),
            )


if __name__ == "__main__":
    unittest.main()
