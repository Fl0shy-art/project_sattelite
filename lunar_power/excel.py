"""Export des résultats détaillés vers un classeur Excel.

Le classeur est construit feuille par feuille : chaque feuille a sa propre
fonction ``_write_*_sheet`` et :func:`write_workbook` se contente de les
enchaîner. Les calculs (rééchantillonnage à 20 min, orientation conseillée
des panneaux) sont séparés de l'écriture pour rester lisibles et testables.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import Any, NamedTuple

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


# ---------------------------------------------------------------------------
# Structures de données intermédiaires
# ---------------------------------------------------------------------------


class DetailIntervalData(NamedTuple):
    """Données par satellite rééchantillonnées à la fin de chaque tranche."""

    times_seconds: np.ndarray
    active: np.ndarray
    positions_m: np.ndarray
    elevations_deg: np.ndarray
    azimuths_deg: np.ndarray
    energy_by_interval_kwh: np.ndarray


class PanelOrientation(NamedTuple):
    """Satellite principal et orientation PV conseillée à chaque instant."""

    principal_names: list[str]
    tilt_deg: np.ndarray
    azimuth_deg: np.ndarray


# ---------------------------------------------------------------------------
# Outils de mise en forme
# ---------------------------------------------------------------------------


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


def _add_sheet(
    workbook: Workbook,
    title: str,
    headers: Sequence[str],
    rows: Iterable[Sequence[Any]],
    max_width: int = 28,
) -> Worksheet:
    """Crée une feuille, y écrit l'en-tête et les lignes, puis la met en forme."""
    sheet = workbook.create_sheet(title)
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    _style_header(sheet)
    _fit_columns(sheet, max_width)
    return sheet


def _satellite_headers(satellite_count: int, fields: Sequence[str]) -> list[str]:
    """Construit les colonnes ``Sat N <champ>`` pour chaque satellite."""
    return [
        f"Sat {satellite_index + 1} {field}"
        for satellite_index in range(satellite_count)
        for field in fields
    ]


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


# ---------------------------------------------------------------------------
# Calculs préalables aux feuilles détaillées
# ---------------------------------------------------------------------------


def _bracketing_indices(
    times_seconds: np.ndarray,
    report_times: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Renvoie les indices des échantillons encadrant chaque instant demandé."""
    right_indices = np.searchsorted(times_seconds, report_times)
    right_indices = np.minimum(right_indices, len(times_seconds) - 1)
    left_indices = np.maximum(right_indices - 1, 0)
    return left_indices, right_indices


def _nearest_indices(
    times_seconds: np.ndarray,
    report_times: np.ndarray,
    left_indices: np.ndarray,
    right_indices: np.ndarray,
) -> np.ndarray:
    """Choisit, pour chaque instant demandé, l'échantillon le plus proche."""
    use_right = (
        report_times - times_seconds[left_indices]
        > times_seconds[right_indices] - report_times
    )
    return np.where(use_right, right_indices, left_indices)


def _interpolation_weights(
    times_seconds: np.ndarray,
    report_times: np.ndarray,
    left_indices: np.ndarray,
    right_indices: np.ndarray,
) -> np.ndarray:
    """Calcule le poids linéaire de l'échantillon de droite (0 si confondus)."""
    left_times = times_seconds[left_indices]
    right_times = times_seconds[right_indices]
    return np.divide(
        report_times - left_times,
        right_times - left_times,
        out=np.zeros_like(report_times),
        where=right_times != left_times,
    )


def _interpolate(
    values: np.ndarray,
    left_indices: np.ndarray,
    right_indices: np.ndarray,
    weights: np.ndarray,
) -> np.ndarray:
    """Interpole linéairement ``values`` le long de son premier axe."""
    # Extension des poids à toutes les dimensions restantes de ``values``.
    weights = weights.reshape((-1,) + (1,) * (values.ndim - 1))
    left_values = values[left_indices]
    return left_values + (values[right_indices] - left_values) * weights


def _detail_interval_data(result: SimulationResult) -> DetailIntervalData:
    """Rééchantillonne les données par satellite aux fins de chaque tranche de 20 min."""
    # Création des instants auxquels les données détaillées seront rapportées.
    times = result.times_seconds
    report_times = np.arange(
        DETAIL_INTERVAL_SECONDS,
        times[-1] + 1,
        DETAIL_INTERVAL_SECONDS,
        dtype=np.float64,
    )
    left, right = _bracketing_indices(times, report_times)

    # États et angles : échantillon le plus proche (valeurs non interpolables).
    nearest = _nearest_indices(times, report_times, left, right)

    # Positions et énergie cumulée : interpolation linéaire.
    weights = _interpolation_weights(times, report_times, left, right)
    positions_m = _interpolate(result.positions_m, left, right, weights)
    cumulative_energy = _interpolate(
        result.cumulative_energy_by_satellite_kwh, left, right, weights
    )

    # Conversion de l'énergie cumulée en énergie produite par intervalle.
    satellite_count = result.power_by_satellite_kw.shape[1]
    energy_by_interval = np.diff(
        np.vstack(
            (
                np.zeros((1, satellite_count), dtype=np.float64),
                cumulative_energy,
            )
        ),
        axis=0,
    )
    return DetailIntervalData(
        times_seconds=report_times,
        active=result.active[nearest],
        positions_m=positions_m,
        elevations_deg=result.elevations_deg[nearest],
        azimuths_deg=result.azimuths_deg[nearest],
        energy_by_interval_kwh=energy_by_interval,
    )


def _panel_orientation(
    active: np.ndarray,
    elevations_deg: np.ndarray,
    azimuths_deg: np.ndarray,
) -> PanelOrientation:
    """Désigne le satellite actif le plus haut et l'orientation PV conseillée.

    Sans satellite actif, le satellite principal vaut ``"Aucun"`` et les
    angles conseillés sont nuls.
    """
    # Choix du satellite actif le plus haut au-dessus de l'horizon.
    has_active_satellite = active.any(axis=1)
    principal_indices = np.argmax(
        np.where(active, elevations_deg, -np.inf),
        axis=1,
    )
    rows = np.arange(len(principal_indices))
    principal_elevations = elevations_deg[rows, principal_indices]
    principal_azimuths = azimuths_deg[rows, principal_indices]

    # Panneau tourné vers ce satellite : inclinaison = 90° - élévation.
    principal_names = [
        f"Sat {index + 1}" if has_active else "Aucun"
        for index, has_active in zip(principal_indices, has_active_satellite)
    ]
    return PanelOrientation(
        principal_names=principal_names,
        tilt_deg=np.where(has_active_satellite, 90.0 - principal_elevations, 0.0),
        azimuth_deg=np.where(has_active_satellite, principal_azimuths, 0.0),
    )


# ---------------------------------------------------------------------------
# Feuilles du classeur
# ---------------------------------------------------------------------------


def _summary_rows(
    result: SimulationResult,
    config: SimulationConfig,
    efficiency_study: EfficiencyStudy,
) -> tuple[tuple[str, Any], ...]:
    """Liste les paramètres et indicateurs globaux de la feuille « Résumé »."""
    # Préparation des indicateurs globaux.
    total_power = result.total_power_kw
    load_coverage = (total_power >= config.base_load_kw).mean() * 100
    active_count = result.active.sum(axis=1)
    produced = result.cumulative_energy_kwh[-1]
    consumed = result.cumulative_consumed_energy_kwh[-1]

    # Puissance minimale à l'optimum, si un rendement suffit.
    optimal_percent = efficiency_study.optimal_efficiency_percent
    if optimal_percent is not None:
        power_at_optimum: float | str = float(
            efficiency_study.minimum_power_kw[optimal_percent - 1]
        )
    else:
        power_at_optimum = "Demande impossible à couvrir"

    return (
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
        ("Énergie produite (kWh)", float(produced)),
        ("Énergie consommée (kWh)", float(consumed)),
        ("Bilan net production-consommation (kWh)", float(produced - consumed)),
        ("Temps où la demande est satisfaite (%)", float(load_coverage)),
        ("Satellites actifs minimum", int(active_count.min())),
        ("Satellites actifs maximum", int(active_count.max())),
        ("Rendement minimal requis (%)", efficiency_study.minimum_required_percent),
        ("Optimum entier recommandé (%)", optimal_percent),
        ("Puissance minimale à l'optimum (kW)", power_at_optimum),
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


def _write_summary_sheet(
    workbook: Workbook,
    result: SimulationResult,
    config: SimulationConfig,
    efficiency_study: EfficiencyStudy,
) -> None:
    """Feuille « Résumé » : paramètres de simulation et résultats globaux."""
    _add_sheet(
        workbook,
        "Résumé",
        ("Paramètre", "Valeur"),
        _summary_rows(result, config, efficiency_study),
    )


def _write_timeline_sheet(
    workbook: Workbook,
    result: SimulationResult,
    config: SimulationConfig,
) -> None:
    """Feuille « Temps » : puissance, consommation et énergies à chaque pas."""
    headers = (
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
    total_power = result.total_power_kw
    active_count = result.active.sum(axis=1)
    rows = (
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
        for index, time_seconds in enumerate(result.times_seconds)
    )
    _add_sheet(workbook, "Temps", headers, rows)


def _detail_rows(
    detail: DetailIntervalData,
    orientation: PanelOrientation,
    satellite_count: int,
) -> Iterator[list[Any]]:
    """Génère les lignes de la feuille « Détail 20 min »."""
    positions_km = detail.positions_m / 1_000
    for row_index, time_seconds in enumerate(detail.times_seconds):
        # Colonnes communes : instant, satellite principal et orientation PV.
        day, hour = _mission_day_and_time(float(time_seconds))
        row: list[Any] = [
            day,
            hour,
            int(detail.active[row_index].sum()),
            orientation.principal_names[row_index],
            float(orientation.tilt_deg[row_index]),
            float(orientation.azimuth_deg[row_index]),
        ]

        # Colonnes propres à chaque satellite.
        for satellite_index in range(satellite_count):
            row.append(bool(detail.active[row_index, satellite_index]))
            row.append(float(detail.elevations_deg[row_index, satellite_index]))
            row.append(float(detail.azimuths_deg[row_index, satellite_index]))
            row.extend(positions_km[row_index, satellite_index].tolist())
            row.append(
                float(detail.energy_by_interval_kwh[row_index, satellite_index])
            )
        yield row


def _write_detail_sheet(
    workbook: Workbook,
    result: SimulationResult,
    config: SimulationConfig,
) -> None:
    """Feuille « Détail 20 min » : suivi par satellite et orientation PV conseillée."""
    detail = _detail_interval_data(result)
    orientation = _panel_orientation(
        detail.active,
        detail.elevations_deg,
        detail.azimuths_deg,
    )
    headers = [
        "Jour (fin d'intervalle)",
        "Heure (fin d'intervalle)",
        "Satellites actifs (fin)",
        "Satellite principal",
        "Inclinaison PV conseillée (°)",
        "Azimut PV conseillé (°)",
        *_satellite_headers(
            config.satellite_count,
            (
                "Actif à la fin",
                "Élévation (°)",
                "Azimut (°)",
                "X (km)",
                "Y (km)",
                "Z (km)",
                "Énergie envoyée pendant 20 min (kWh)",
            ),
        ),
    ]
    _add_sheet(
        workbook,
        "Détail 20 min",
        headers,
        _detail_rows(detail, orientation, config.satellite_count),
        max_width=36,
    )


def _satellite_rows(
    result: SimulationResult,
    satellite_count: int,
) -> Iterator[list[Any]]:
    """Génère les lignes de la feuille « Satellites » (un pas de temps par ligne)."""
    positions_km = result.positions_m / 1_000
    for time_index, time_seconds in enumerate(result.times_seconds):
        row: list[Any] = [float(time_seconds / 3_600)]
        for satellite_index in range(satellite_count):
            cell = (time_index, satellite_index)
            row.extend(positions_km[cell].tolist())
            row.append(float(result.elevations_deg[cell]))
            row.append(bool(result.illuminated[cell]))
            row.append(bool(result.visible[cell]))
            row.append(float(result.power_by_satellite_kw[cell]))
            row.append(float(result.energy_by_satellite_kwh[cell]))
            row.append(float(result.cumulative_energy_by_satellite_kwh[cell]))
        yield row


def _write_satellites_sheet(
    workbook: Workbook,
    result: SimulationResult,
    config: SimulationConfig,
) -> None:
    """Feuille « Satellites » : positions, visibilité et production par satellite."""
    headers = [
        "Temps (h)",
        *_satellite_headers(
            config.satellite_count,
            (
                "X (km)",
                "Y (km)",
                "Z (km)",
                "Élévation (°)",
                "Éclairé",
                "Visible",
                "Puissance (kW)",
                "Énergie produite intervalle (kWh)",
                "Énergie produite cumulée (kWh)",
            ),
        ),
    ]
    _add_sheet(
        workbook,
        "Satellites",
        headers,
        _satellite_rows(result, config.satellite_count),
        max_width=20,
    )


def _write_efficiency_sheet(
    workbook: Workbook,
    study: EfficiencyStudy,
) -> None:
    """Feuille « Rendement » : résultats du balayage des rendements."""
    headers = (
        "Rendement global (%)",
        "Puissance minimale (kW)",
        "Puissance moyenne (kW)",
        "Puissance maximale (kW)",
        "Énergie produite (kWh)",
        "Demande satisfaite (%)",
        "Demande couverte en continu",
    )
    rows = (
        (
            int(efficiency_percent),
            float(study.minimum_power_kw[index]),
            float(study.average_power_kw[index]),
            float(study.maximum_power_kw[index]),
            float(study.total_energy_kwh[index]),
            float(study.load_coverage_percent[index]),
            bool(study.load_met_continuously[index]),
        )
        for index, efficiency_percent in enumerate(study.efficiencies_percent)
    )
    _add_sheet(workbook, "Rendement", headers, rows)


def _required_satellites_row(
    study: SatelliteCountStudy,
    index: int,
    efficiency_percent: int,
    maximum_tested: int,
) -> tuple[int, int | str, int | str, float | str, bool]:
    """Construit une ligne de la feuille « Satellites requis »."""
    satellite_count = int(study.minimum_satellite_count[index])

    # Une valeur nulle indique qu'aucune constellation testée ne suffit.
    if not satellite_count:
        return efficiency_percent, f">{maximum_tested}", "-", "-", False

    constellation = satellite_count - 1
    minimum_active = int(study.minimum_active_satellites[constellation])
    minimum_power = (
        study.minimum_power_at_full_efficiency_kw[constellation]
        * efficiency_percent
        / 100.0
    )
    return efficiency_percent, satellite_count, minimum_active, minimum_power, True


def _write_required_sheet(
    workbook: Workbook,
    study: SatelliteCountStudy,
) -> None:
    """Feuille « Satellites requis » : minimum de satellites par rendement."""
    headers = (
        "Rendement global (%)",
        "Satellites minimum requis",
        "Satellites actifs minimum",
        "Puissance minimale (kW)",
        "Demande couverte en continu",
    )
    maximum_tested = int(study.tested_satellite_count[-1])
    rows = (
        _required_satellites_row(
            study, index, int(efficiency_percent), maximum_tested
        )
        for index, efficiency_percent in enumerate(study.efficiencies_percent)
    )
    _add_sheet(workbook, "Satellites requis", headers, rows)


def _write_constellations_sheet(
    workbook: Workbook,
    study: SatelliteCountStudy,
    config: SimulationConfig,
) -> None:
    """Feuille « Constellations » : comparaison au rendement configuré."""
    headers = (
        "Nombre de satellites",
        "Satellites actifs minimum",
        "Satellites actifs en moyenne",
        "Satellites actifs maximum",
        "Puissance minimale à rendement configuré (kW)",
        "Demande satisfaite (%)",
        "Demande couverte en continu",
    )
    minimum_power = (
        study.minimum_power_at_full_efficiency_kw * config.system_efficiency
    )
    coverage = study.load_coverage_at_configured_efficiency_percent
    rows = (
        (
            int(satellite_count),
            int(study.minimum_active_satellites[index]),
            float(study.average_active_satellites[index]),
            int(study.maximum_active_satellites[index]),
            float(minimum_power[index]),
            float(coverage[index]),
            bool(minimum_power[index] >= config.base_load_kw),
        )
        for index, satellite_count in enumerate(study.tested_satellite_count)
    )
    _add_sheet(workbook, "Constellations", headers, rows)


def _write_solutions_sheet(
    workbook: Workbook,
    solutions: Sequence[SatelliteSolution],
) -> None:
    """Feuille « Top 5 solutions » : meilleures solutions économiques."""
    headers = (
        "Rang",
        "Nombre de satellites",
        "Rendement minimal requis (%)",
        "Prix unitaire estimé",
        "Prix total estimé",
        "Puissance minimale garantie (kW)",
        "Puissance moyenne (kW)",
        "Puissance maximale (kW)",
    )
    if solutions:
        rows: Iterable[Sequence[Any]] = (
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
            for rank, solution in enumerate(solutions, start=1)
        )
    else:
        rows = (("Aucune solution ne couvre la charge dans la limite testée.",),)
    _add_sheet(workbook, "Top 5 solutions", headers, rows)


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------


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
        ``Rendement``, ``Satellites requis``, ``Constellations`` et
        ``Top 5 solutions``.
    """
    workbook = Workbook()
    # Suppression de la feuille vide par défaut : chaque feuille est créée ci-dessous.
    workbook.remove(workbook.active)

    _write_summary_sheet(workbook, result, config, efficiency_study)
    _write_timeline_sheet(workbook, result, config)
    _write_detail_sheet(workbook, result, config)
    _write_satellites_sheet(workbook, result, config)
    _write_efficiency_sheet(workbook, efficiency_study)
    _write_required_sheet(workbook, satellite_count_study)
    _write_constellations_sheet(workbook, satellite_count_study, config)
    _write_solutions_sheet(workbook, solutions)

    workbook.save(path)
