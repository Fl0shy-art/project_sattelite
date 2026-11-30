"""Export des résultats détaillés vers un classeur Excel."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from lunar_power.config import MOON_RADIUS_M, SECONDS_PER_DAY, SimulationConfig
from lunar_power.economics import SatelliteSolution
from lunar_power.efficiency import (
    EfficiencyStudy,
    SatelliteCountStudy,
)
from lunar_power.simulation import SimulationResult

DETAIL_INTERVAL_SECONDS = 20 * 60


def _style_header(sheet: Worksheet) -> None:
    """Met en évidence les en-têtes et active le filtre de la feuille."""
    # Mise en forme de la ligne d'en-tête.
    for cell in sheet[1]:
        cell.font = Font(bold=True)

    # Conservation de l'en-tête à l'écran et activation des filtres.
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def _fit_columns(sheet: Worksheet, max_width: int = 28) -> None:
    """Ajuste les colonnes d'après leur contenu sans dépasser ``max_width``."""
    # Calcul de la largeur de chaque colonne à partir de son contenu.
    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        width = max(len(str(cell.value or "")) for cell in column) + 2
        sheet.column_dimensions[letter].width = min(width, max_width)


def _detail_interval_data(
    result: SimulationResult,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    """Rééchantillonne les données par satellite aux fins de chaque tranche de 20 min."""
    # Création des instants auxquels les données détaillées seront rapportées.
    report_times = np.arange(
        DETAIL_INTERVAL_SECONDS,
        result.times_seconds[-1] + 1,
        DETAIL_INTERVAL_SECONDS,
        dtype=np.float64,
    )

    # Sélection des échantillons les plus proches pour les états et les angles.
    right_indices = np.searchsorted(result.times_seconds, report_times)
    right_indices = np.minimum(right_indices, len(result.times_seconds) - 1)
    left_indices = np.maximum(right_indices - 1, 0)
    use_right = (
        report_times - result.times_seconds[left_indices]
        > result.times_seconds[right_indices] - report_times
    )
    nearest_indices = np.where(use_right, right_indices, left_indices)
    active = result.active[nearest_indices]
    elevations_deg = result.elevations_deg[nearest_indices]
    azimuths_deg = result.azimuths_deg[nearest_indices]

    # Interpolation des positions et de l'énergie cumulée aux instants demandés.
    satellite_count = result.power_by_satellite_kw.shape[1]
    left_times = result.times_seconds[left_indices]
    right_times = result.times_seconds[right_indices]
    interpolation_weight = np.divide(
        report_times - left_times,
        right_times - left_times,
        out=np.zeros_like(report_times),
        where=right_times != left_times,
    )
    positions_m = result.positions_m[left_indices] + (
        result.positions_m[right_indices] - result.positions_m[left_indices]
    ) * interpolation_weight[:, None, None]
    cumulative_energy = (
        result.cumulative_energy_by_satellite_kwh[left_indices]
        + (
            result.cumulative_energy_by_satellite_kwh[right_indices]
            - result.cumulative_energy_by_satellite_kwh[left_indices]
        )
        * interpolation_weight[:, None]
    )

    # Conversion de l'énergie cumulée en énergie produite par intervalle.
    energy_by_interval = np.diff(
        np.vstack(
            (
                np.zeros((1, satellite_count), dtype=np.float64),
                cumulative_energy,
            )
        ),
        axis=0,
    )
    return (
        report_times,
        active,
        positions_m,
        elevations_deg,
        azimuths_deg,
        energy_by_interval,
    )


def _mission_day_and_time(time_seconds: float) -> tuple[int, str]:
    """Formate l'instant de fin en jour de mission et heure ``HH:MM``."""
    # Conversion de la durée écoulée en jour de mission et secondes dans ce jour.
    elapsed_seconds = int(time_seconds)
    day = (elapsed_seconds - 1) // SECONDS_PER_DAY + 1
    seconds_in_day = elapsed_seconds - (day - 1) * SECONDS_PER_DAY

    # Cas particulier de la fin exacte d'une journée.
    if seconds_in_day == SECONDS_PER_DAY:
        return day, "24:00"

    # Formatage de l'heure et des minutes.
    hours, remainder = divmod(seconds_in_day, 3_600)
    minutes = remainder // 60
    return day, f"{hours:02d}:{minutes:02d}"


def write_workbook(
    result: SimulationResult,
    config: SimulationConfig,
    efficiency_study: EfficiencyStudy,
    satellite_count_study: SatelliteCountStudy,
    path: Path,
    solutions: tuple[SatelliteSolution, ...] = (),
) -> None:
    """Enregistre les séries détaillées et les analyses dans un classeur Excel.

    Args:
        result: Simulation de la constellation sélectionnée.
        config: Paramètres utilisés pour cette simulation.
        efficiency_study: Résultats du balayage des rendements de 1 à 100 %.
        satellite_count_study: Minimum de satellites pour chaque rendement.
        path: Chemin du fichier ``.xlsx`` à créer.
        solutions: Solutions économiques classées, si elles ont été calculées.

    Sheets:
        ``Résumé``, ``Temps``, ``Détail 20 min``, ``Satellites``,
        ``Rendement``, ``Satellites requis`` et ``Constellations``.
    """
    workbook = Workbook()
    summary = workbook.active
    summary.title = "Résumé"

    # Préparation des indicateurs communs aux feuilles du classeur.
    total_power = result.total_power_kw
    load_coverage = (total_power >= config.base_load_kw).mean() * 100
    active_count = result.active.sum(axis=1)
    optimal_index = (
        efficiency_study.optimal_efficiency_percent - 1
        if efficiency_study.optimal_efficiency_percent is not None
        else None
    )

    # Écriture du résumé des paramètres et des résultats globaux.
    summary_rows = (
        ("Paramètre", "Valeur"),
        ("Durée simulée (jours)", config.duration_days),
        ("Pas de temps (secondes)", config.time_step_seconds),
        ("Nombre de satellites", config.satellite_count),
        ("Prix estimé par satellite (unité monétaire)", result.unit_price_satellite),
        (
            "Prix estimé de la constellation (unité monétaire)",
            result.unit_price_satellite * config.satellite_count,
        ),
        ("Altitude orbitale (km)", config.altitude_m / 1_000),
        ("Rayon lunaire (km)", MOON_RADIUS_M / 1_000),
        ("Surface d'un miroir (m²)", config.mirror_area_m2),
        ("Réflectivité du miroir (%)", config.mirror_reflectivity * 100),
        ("Surface des panneaux PV (m²)", config.panel_area_m2),
        (
            "Puissance surfacique nominale PV (W/m²)",
            config.panel_specific_power_w_m2,
        ),
        ("Puissance nominale PV (kW, sans plafond)", config.panel_rated_power_kw),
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
        (
            "Hypothèse optique",
            "Orientation optimale du miroir et suivi du panneau vers le satellite actif le plus haut",
        ),
        (
            "Limite PV",
            "Puissance nominale informative seulement ; aucun plafond total appliqué",
        ),
    )
    for row in summary_rows:
        summary.append(row)
    _style_header(summary)
    _fit_columns(summary)

    # Export de la puissance, de la consommation et des énergies dans le temps.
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

    # Calcul des données rééchantillonnées et des recommandations d'orientation.
    (
        detail_times,
        detail_active,
        detail_positions_m,
        detail_elevations,
        detail_azimuths,
        detail_energy,
    ) = _detail_interval_data(result)

    # Identification du satellite principal et des angles conseillés.
    has_active_satellite = detail_active.any(axis=1)
    principal_satellite_indices = np.argmax(
        np.where(detail_active, detail_elevations, -np.inf),
        axis=1,
    )
    principal_elevations = detail_elevations[
        np.arange(len(detail_times)),
        principal_satellite_indices,
    ]
    principal_azimuths = detail_azimuths[
        np.arange(len(detail_times)),
        principal_satellite_indices,
    ]
    principal_satellite_names = [
        f"Sat {index + 1}" if has_active_satellite[row_index] else "Aucun"
        for row_index, index in enumerate(principal_satellite_indices)
    ]
    recommended_tilt_deg = np.where(
        has_active_satellite,
        90.0 - principal_elevations,
        0.0,
    )
    recommended_azimuth_deg = np.where(
        has_active_satellite,
        principal_azimuths,
        0.0,
    )
    detail_sheet = workbook.create_sheet("Détail 20 min")
    detail_headers = [
        "Jour (fin d'intervalle)",
        "Heure (fin d'intervalle)",
        "Satellites actifs (fin)",
        "Satellite principal",
        "Inclinaison PV conseillée (°)",
        "Azimut PV conseillé (°)",
    ]
    for satellite_index in range(config.satellite_count):
        satellite = f"Sat {satellite_index + 1}"
        detail_headers.extend(
            (
                f"{satellite} Actif à la fin",
                f"{satellite} Élévation (°)",
                f"{satellite} Azimut (°)",
                f"{satellite} X (km)",
                f"{satellite} Y (km)",
                f"{satellite} Z (km)",
                f"{satellite} Énergie envoyée pendant 20 min (kWh)",
            )
        )
    detail_sheet.append(detail_headers)
    for row_index, time_seconds in enumerate(detail_times):
        day, hour = _mission_day_and_time(float(time_seconds))
        row: list[int | str | float | bool] = [
            day,
            hour,
            int(detail_active[row_index].sum()),
            principal_satellite_names[row_index],
            float(recommended_tilt_deg[row_index]),
            float(recommended_azimuth_deg[row_index]),
        ]
        for satellite_index in range(config.satellite_count):
            row.extend(
                (
                    bool(detail_active[row_index, satellite_index]),
                    float(detail_elevations[row_index, satellite_index]),
                    float(detail_azimuths[row_index, satellite_index]),
                    float(
                        detail_positions_m[
                            row_index, satellite_index, 0
                        ]
                        / 1_000
                    ),
                    float(
                        detail_positions_m[
                            row_index, satellite_index, 1
                        ]
                        / 1_000
                    ),
                    float(
                        detail_positions_m[
                            row_index, satellite_index, 2
                        ]
                        / 1_000
                    ),
                    float(detail_energy[row_index, satellite_index]),
                )
            )
        detail_sheet.append(row)
    _style_header(detail_sheet)
    _fit_columns(detail_sheet, max_width=36)

    # Export détaillé des positions, de la visibilité et de la production par satellite.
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

    # Export des résultats de l'étude de rendement.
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

    # Export du nombre minimal de satellites pour chaque rendement testé.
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
    for index, efficiency_percent in enumerate(
        satellite_count_study.efficiencies_percent
    ):
        satellite_count = int(
            satellite_count_study.minimum_satellite_count[index]
        )

        # Une valeur nulle indique qu'aucune constellation testée ne suffit.
        if satellite_count:
            min_active = int(
                satellite_count_study.minimum_active_satellites[
                    satellite_count - 1
                ]
            )
            minimum_power = (
                satellite_count_study.minimum_power_at_full_efficiency_kw[
                    satellite_count - 1
                ]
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

    # Comparaison des constellations testées au rendement configuré.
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
            satellite_count_study.minimum_power_at_full_efficiency_kw[index]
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

    # Export des meilleures solutions économiques, si elles sont disponibles.
    solutions_sheet = workbook.create_sheet("Top 5 solutions")
    solutions_sheet.append(
        (
            "Rang",
            "Nombre de satellites",
            "Rendement minimal requis (%)",
            "Prix unitaire estimé",
            "Prix total estimé",
            "Puissance minimale garantie (kW)",
            "Puissance moyenne (kW)",
            "Puissance maximale (kW)",
        )
    )

    # Écriture des solutions calculées ou du message d'absence de solution.
    if solutions:
        for rank, solution in enumerate(solutions, start=1):
            solutions_sheet.append(
                (
                    rank,
                    solution.satellite_count,
                    solution.efficiency_percent,
                    solution.unit_price,
                    solution.total_price,
                    solution.minimum_power_kw,
                    solution.average_power_kw,
                    solution.maximum_power_kw,
                )
            )
    else:
        solutions_sheet.append(
            ("Aucune solution ne couvre la charge dans la limite testée.",)
        )
    _style_header(solutions_sheet)
    _fit_columns(solutions_sheet)

    # Enregistrement du classeur à l'emplacement demandé.
    workbook.save(path)
