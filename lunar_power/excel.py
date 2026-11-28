"""Export des résultats détaillés vers un classeur Excel."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from lunar_power.config import MOON_RADIUS_M, SimulationConfig
from lunar_power.efficiency import (
    EfficiencyStudy,
    SatelliteCountStudy,
)
from lunar_power.simulation import SimulationResult


def _style_header(sheet: Worksheet) -> None:
    """Met en évidence les en-têtes et active le filtre de la feuille."""
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def _fit_columns(sheet: Worksheet, max_width: int = 28) -> None:
    """Ajuste les colonnes d'après leur contenu sans dépasser ``max_width``."""
    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        width = max(len(str(cell.value or "")) for cell in column) + 2
        sheet.column_dimensions[letter].width = min(width, max_width)


def write_workbook(
    result: SimulationResult,
    config: SimulationConfig,
    efficiency_study: EfficiencyStudy,
    satellite_count_study: SatelliteCountStudy,
    path: Path,
) -> None:
    """Enregistre les séries détaillées et les analyses dans un classeur Excel.

    Args:
        result: Simulation de la constellation sélectionnée.
        config: Paramètres utilisés pour cette simulation.
        efficiency_study: Résultats du balayage des rendements de 1 à 100 %.
        satellite_count_study: Minimum de satellites pour chaque rendement.
        path: Chemin du fichier ``.xlsx`` à créer.

    Sheets:
        ``Résumé``, ``Temps``, ``Satellites``, ``Rendement``,
        ``Satellites requis`` et ``Constellations``.
    """
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Résumé"

    total_power = result.total_power_kw
    load_coverage = (total_power >= config.base_load_kw).mean() * 100
    active_count = result.active.sum(axis=1)
    optimal_index = (
        efficiency_study.optimal_efficiency_percent - 1
        if efficiency_study.optimal_efficiency_percent is not None
        else None
    )
    summary_rows = (
        ("Paramètre", "Valeur"),
        ("Durée simulée (jours)", config.duration_days),
        ("Pas de temps (secondes)", config.time_step_seconds),
        ("Nombre de satellites", config.satellite_count),
        ("Altitude orbitale (km)", config.altitude_m / 1_000),
        ("Rayon lunaire (km)", MOON_RADIUS_M / 1_000),
        ("Surface d'un miroir (m²)", config.mirror_area_m2),
        ("Rendement global simulé (%)", config.system_efficiency * 100),
        ("Consommation constante de la base (kW)", config.base_load_kw),
        ("Puissance moyenne (kW)", float(total_power.mean())),
        ("Puissance minimale (kW)", float(total_power.min())),
        ("Puissance maximale (kW)", float(total_power.max())),
        ("Énergie produite (kWh)", float(result.cumulative_energy_kwh[-1])),
        (
            "Énergie consommée (kWh)",
            float(result.cumulative_consumed_energy_kwh[-1]),
        ),
        (
            "Bilan net production-consommation (kWh)",
            float(
                result.cumulative_energy_kwh[-1]
                - result.cumulative_consumed_energy_kwh[-1]
            ),
        ),
        ("Temps où la demande est satisfaite (%)", float(load_coverage)),
        ("Satellites actifs minimum", int(active_count.min())),
        ("Satellites actifs maximum", int(active_count.max())),
        (
            "Rendement minimal requis (%)",
            efficiency_study.minimum_required_percent,
        ),
        (
            "Optimum entier recommandé (%)",
            efficiency_study.optimal_efficiency_percent,
        ),
        (
            "Puissance minimale à l'optimum (kW)",
            (
                float(efficiency_study.minimum_power_kw[optimal_index])
                if optimal_index is not None
                else "Demande impossible à couvrir"
            ),
        ),
        (
            "Critère d'optimum",
            "Plus faible rendement entier couvrant la demande en continu",
        ),
        ("Hypothèse", "Rendement global appliqué à toute la chaîne énergétique"),
    )
    for row in summary_rows:
        summary.append(row)
    _style_header(summary)
    _fit_columns(summary)

    timeline = workbook.create_sheet("Temps")
    timeline.append(
        (
            "Temps (s)",
            "Temps (h)",
            "Satellites actifs",
            "Puissance totale (kW)",
            "Consommation de la base (kW)",
            "Bilan de puissance (kW)",
            "Énergie produite (kWh)",
            "Énergie consommée (kWh)",
            "Énergie produite cumulée (kWh)",
            "Énergie consommée cumulée (kWh)",
            "Demande satisfaite",
        )
    )
    for index, time_seconds in enumerate(result.times_seconds):
        timeline.append(
            (
                float(time_seconds),
                float(time_seconds / 3_600),
                int(active_count[index]),
                float(total_power[index]),
                float(result.consumption_power_kw[index]),
                float(result.net_power_kw[index]),
                float(result.energy_by_satellite_kwh[index].sum()),
                float(result.energy_consumed_by_interval_kwh[index]),
                float(result.cumulative_energy_kwh[index]),
                float(result.cumulative_consumed_energy_kwh[index]),
                bool(total_power[index] >= config.base_load_kw),
            )
        )
    _style_header(timeline)
    _fit_columns(timeline)

    details = workbook.create_sheet("Satellites")
    headers = ["Temps (h)"]
    for satellite_index in range(config.satellite_count):
        satellite = f"Sat {satellite_index + 1}"
        headers.extend(
            (
                f"{satellite} X (km)",
                f"{satellite} Y (km)",
                f"{satellite} Z (km)",
                f"{satellite} Élévation (°)",
                f"{satellite} Éclairé",
                f"{satellite} Visible",
                f"{satellite} Puissance (kW)",
                f"{satellite} Énergie produite intervalle (kWh)",
                f"{satellite} Énergie produite cumulée (kWh)",
            )
        )
    details.append(headers)

    positions_km = result.positions_m / 1_000
    for time_index, time_seconds in enumerate(result.times_seconds):
        row = [float(time_seconds / 3_600)]
        for satellite_index in range(config.satellite_count):
            row.extend(
                (
                    float(positions_km[time_index, satellite_index, 0]),
                    float(positions_km[time_index, satellite_index, 1]),
                    float(positions_km[time_index, satellite_index, 2]),
                    float(result.elevations_deg[time_index, satellite_index]),
                    bool(result.illuminated[time_index, satellite_index]),
                    bool(result.visible[time_index, satellite_index]),
                    float(result.power_by_satellite_kw[time_index, satellite_index]),
                    float(result.energy_by_satellite_kwh[time_index, satellite_index]),
                    float(
                        result.cumulative_energy_by_satellite_kwh[
                            time_index, satellite_index
                        ]
                    ),
                )
            )
        details.append(row)
    _style_header(details)
    _fit_columns(details, max_width=20)

    efficiency_sheet = workbook.create_sheet("Rendement")
    efficiency_sheet.append(
        (
            "Rendement global (%)",
            "Puissance minimale (kW)",
            "Puissance moyenne (kW)",
            "Puissance maximale (kW)",
            "Énergie produite (kWh)",
            "Demande satisfaite (%)",
            "Demande couverte en continu",
        )
    )
    for index, efficiency_percent in enumerate(
        efficiency_study.efficiencies_percent
    ):
        efficiency_sheet.append(
            (
                int(efficiency_percent),
                float(efficiency_study.minimum_power_kw[index]),
                float(efficiency_study.average_power_kw[index]),
                float(efficiency_study.maximum_power_kw[index]),
                float(efficiency_study.total_energy_kwh[index]),
                float(efficiency_study.load_coverage_percent[index]),
                bool(efficiency_study.load_met_continuously[index]),
            )
        )
    _style_header(efficiency_sheet)
    _fit_columns(efficiency_sheet)

    required_sheet = workbook.create_sheet("Satellites requis")
    required_sheet.append(
        (
            "Rendement global (%)",
            "Satellites minimum requis",
            "Satellites actifs minimum",
            "Puissance minimale (kW)",
            "Demande couverte en continu",
        )
    )
    maximum_tested = int(satellite_count_study.tested_satellite_count[-1])
    power_per_satellite_at_100_percent = (
        config.solar_irradiance_w_m2 * config.mirror_area_m2 / 1_000.0
    )
    for index, efficiency_percent in enumerate(
        satellite_count_study.efficiencies_percent
    ):
        satellite_count = int(
            satellite_count_study.minimum_satellite_count[index]
        )
        if satellite_count:
            min_active = int(
                satellite_count_study.minimum_active_satellites[
                    satellite_count - 1
                ]
            )
            minimum_power = (
                min_active
                * power_per_satellite_at_100_percent
                * int(efficiency_percent)
                / 100.0
            )
            count_value: int | str = satellite_count
            active_value: int | str = min_active
            power_value: float | str = minimum_power
            achieved = True
        else:
            count_value = f">{maximum_tested}"
            active_value = "-"
            power_value = "-"
            achieved = False
        required_sheet.append(
            (
                int(efficiency_percent),
                count_value,
                active_value,
                power_value,
                achieved,
            )
        )
    _style_header(required_sheet)
    _fit_columns(required_sheet)

    constellation_sheet = workbook.create_sheet("Constellations")
    constellation_sheet.append(
        (
            "Nombre de satellites",
            "Satellites actifs minimum",
            "Satellites actifs en moyenne",
            "Satellites actifs maximum",
            "Puissance minimale à rendement configuré (kW)",
            "Demande satisfaite (%)",
            "Demande couverte en continu",
        )
    )
    for index, satellite_count in enumerate(
        satellite_count_study.tested_satellite_count
    ):
        minimum_power = (
            satellite_count_study.minimum_active_satellites[index]
            * power_per_satellite_at_100_percent
            * config.system_efficiency
        )
        constellation_sheet.append(
            (
                int(satellite_count),
                int(satellite_count_study.minimum_active_satellites[index]),
                float(satellite_count_study.average_active_satellites[index]),
                int(satellite_count_study.maximum_active_satellites[index]),
                float(minimum_power),
                float(
                    satellite_count_study.load_coverage_at_configured_efficiency_percent[
                        index
                    ]
                ),
                bool(minimum_power >= config.base_load_kw),
            )
        )
    _style_header(constellation_sheet)
    _fit_columns(constellation_sheet)

    workbook.save(path)
