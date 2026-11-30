"""Étude de sensibilité du système à son rendement global."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math

import numpy as np
from numpy.typing import NDArray

from lunar_power.config import SimulationConfig
from lunar_power.simulation import (
    SimulationResult,
    satellite_power_potential,
)

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]
BoolArray = NDArray[np.bool_]


@dataclass(frozen=True)
class EfficiencyStudy:
    """Mesures de production pour chaque rendement entier de 1 à 100 %.

    Les champs de puissance sont en kW, l'énergie en kWh et la couverture en
    pourcentage des instants simulés.
    """

    efficiencies_percent: IntArray
    minimum_power_kw: FloatArray
    average_power_kw: FloatArray
    maximum_power_kw: FloatArray
    total_energy_kwh: FloatArray
    load_coverage_percent: FloatArray
    load_met_continuously: BoolArray
    minimum_required_percent: float | None
    optimal_efficiency_percent: int | None


@dataclass(frozen=True)
class SatelliteCountStudy:
    """Minimum de satellites et activité mesurés pour chaque rendement.

    Une valeur nulle dans ``minimum_satellite_count`` signifie que la
    consommation n'a pas été couverte avant la limite de recherche.
    """

    efficiencies_percent: IntArray
    minimum_satellite_count: IntArray
    tested_satellite_count: IntArray
    minimum_active_satellites: IntArray
    average_active_satellites: FloatArray
    maximum_active_satellites: IntArray
    minimum_power_at_full_efficiency_kw: FloatArray
    average_power_at_full_efficiency_kw: FloatArray
    maximum_power_at_full_efficiency_kw: FloatArray
    load_coverage_at_configured_efficiency_percent: FloatArray


def study_efficiency(
    result: SimulationResult,
    config: SimulationConfig,
) -> EfficiencyStudy:
    """Évalue l'effet du rendement sur la puissance et l'énergie livrées.

    Le rendement agit linéairement dans le modèle : on réutilise donc les
    états géométriques de la simulation et on calcule les 100 scénarios sans
    recalculer les orbites.

    L'optimum retenu est le rendement entier le plus faible qui maintient la
    puissance au-dessus de la consommation à chaque instant échantillonné.

    Args:
        result: Géométrie et états de la constellation simulée.
        config: Paramètres physiques et consommation de la base.

    Returns:
        Statistiques de puissance, d'énergie et de continuité pour 1–100 %.
    """
    # Construction des scénarios de rendement à partir de la puissance maximale.
    efficiencies = np.arange(1, 101, dtype=np.int64)
    power_at_full_efficiency = (
        result.power_by_satellite_at_full_efficiency_kw.sum(axis=1)
    )
    power_by_efficiency = (
        power_at_full_efficiency[:, None]
        * efficiencies[None, :]
        / 100.0
    )

    # Calcul des statistiques de puissance, d'énergie et de couverture.
    interval_hours = np.diff(result.times_seconds) / 3_600.0
    energy_by_interval = (
        (power_by_efficiency[:-1] + power_by_efficiency[1:])
        * 0.5
        * interval_hours[:, None]
    )
    minimum_power = power_by_efficiency.min(axis=0)
    load_coverage = (
        (power_by_efficiency >= config.base_load_kw).mean(axis=0) * 100.0
    )

    # Détermination du seuil théorique et du premier rendement entier viable.
    minimum_power_at_full_efficiency = float(power_at_full_efficiency.min())
    if minimum_power_at_full_efficiency == 0:
        minimum_required_percent = None
        optimal_efficiency_percent = None
    else:
        minimum_required_percent = (
            config.base_load_kw
            / minimum_power_at_full_efficiency
            * 100.0
        )
        if minimum_required_percent > 100.0:
            optimal_efficiency_percent = None
        else:
            optimal_efficiency_percent = max(
                1,
                math.ceil(minimum_required_percent - 1e-12),
            )

    return EfficiencyStudy(
        efficiencies_percent=efficiencies,
        minimum_power_kw=minimum_power,
        average_power_kw=power_by_efficiency.mean(axis=0),
        maximum_power_kw=power_by_efficiency.max(axis=0),
        total_energy_kwh=energy_by_interval.sum(axis=0),
        load_coverage_percent=load_coverage,
        load_met_continuously=minimum_power >= config.base_load_kw,
        minimum_required_percent=minimum_required_percent,
        optimal_efficiency_percent=optimal_efficiency_percent,
    )


def study_satellite_counts(
    config: SimulationConfig,
    maximum_satellites: int = 128,
) -> SatelliteCountStudy:
    """Cherche le premier nombre de satellites couvrant la consommation.

    Chaque candidat est réparti sur les plans polaires puis évalué aux mêmes
    instants. La recherche s'arrête dès que tous les rendements de 1 à 100 %
    ont un candidat suffisant, ou lorsque ``maximum_satellites`` est atteint.

    Args:
        config: Durée, pas de temps, rendement utilisé pour la couverture
            complémentaire et consommation de la base.
        maximum_satellites: Dernière taille de constellation testée au maximum.

    Returns:
        Minimum trouvé pour chaque rendement et statistiques d'activité des
        constellations effectivement testées.

    Raises:
        ValueError: Si la limite de recherche n'est pas positive.
    """
    # Validation de la limite et initialisation des séries de résultats.
    if maximum_satellites < 1:
        raise ValueError("La limite de recherche doit être positive.")

    efficiencies = np.arange(1, 101, dtype=np.int64)
    minimum_count_by_efficiency = np.zeros(100, dtype=np.int64)
    tested_counts: list[int] = []
    minimum_active_counts: list[int] = []
    average_active_counts: list[float] = []
    maximum_active_counts: list[int] = []
    minimum_power_at_full_efficiency: list[float] = []
    average_power_at_full_efficiency: list[float] = []
    maximum_power_at_full_efficiency: list[float] = []
    coverage_at_configured_efficiency: list[float] = []

    # Évaluation successive des constellations jusqu'à couverture complète.
    for satellite_count in range(1, maximum_satellites + 1):
        candidate_config = replace(config, satellite_count=satellite_count)
        active, power_potential = satellite_power_potential(candidate_config)
        active_counts = active.sum(axis=1)
        total_power_at_full_efficiency = power_potential.sum(axis=1)

        # Enregistrement des statistiques d'activité et de puissance.
        minimum_active = int(active_counts.min())
        tested_counts.append(satellite_count)
        minimum_active_counts.append(minimum_active)
        average_active_counts.append(float(active_counts.mean()))
        maximum_active_counts.append(int(active_counts.max()))
        minimum_power_at_full_efficiency.append(
            float(total_power_at_full_efficiency.min())
        )
        average_power_at_full_efficiency.append(
            float(total_power_at_full_efficiency.mean())
        )
        maximum_power_at_full_efficiency.append(
            float(total_power_at_full_efficiency.max())
        )
        configured_power = total_power_at_full_efficiency * config.system_efficiency
        coverage_at_configured_efficiency.append(
            float((configured_power >= config.base_load_kw).mean() * 100.0)
        )

        # Enregistrement du premier nombre de satellites viable par rendement.
        minimum_power = (
            total_power_at_full_efficiency.min()
            * efficiencies
            / 100.0
        )
        newly_sufficient = (minimum_count_by_efficiency == 0) & (
            minimum_power >= config.base_load_kw
        )
        minimum_count_by_efficiency[newly_sufficient] = satellite_count

        # Arrêt anticipé lorsque toutes les efficacités ont une solution.
        if np.all(minimum_count_by_efficiency > 0):
            break

    # Conversion des résultats accumulés en tableaux typés.
    return SatelliteCountStudy(
        efficiencies_percent=efficiencies,
        minimum_satellite_count=minimum_count_by_efficiency,
        tested_satellite_count=np.asarray(tested_counts, dtype=np.int64),
        minimum_active_satellites=np.asarray(
            minimum_active_counts,
            dtype=np.int64,
        ),
        average_active_satellites=np.asarray(
            average_active_counts,
            dtype=np.float64,
        ),
        maximum_active_satellites=np.asarray(
            maximum_active_counts,
            dtype=np.int64,
        ),
        minimum_power_at_full_efficiency_kw=np.asarray(
            minimum_power_at_full_efficiency,
            dtype=np.float64,
        ),
        average_power_at_full_efficiency_kw=np.asarray(
            average_power_at_full_efficiency,
            dtype=np.float64,
        ),
        maximum_power_at_full_efficiency_kw=np.asarray(
            maximum_power_at_full_efficiency,
            dtype=np.float64,
        ),
        load_coverage_at_configured_efficiency_percent=np.asarray(
            coverage_at_configured_efficiency,
            dtype=np.float64,
        ),
    )