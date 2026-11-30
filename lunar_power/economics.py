"""Classement des constellations selon leur coût et leur production."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lunar_power.config import SimulationConfig
from lunar_power.efficiency import SatelliteCountStudy


@dataclass(frozen=True)
class SatelliteSolution:
    """Configuration réalisable avec le rendement minimal pour sa constellation."""

    satellite_count: int
    efficiency_percent: int
    unit_price: float
    total_price: float
    minimum_power_kw: float
    average_power_kw: float
    maximum_power_kw: float


def top_satellite_solutions(
    study: SatelliteCountStudy,
    config: SimulationConfig,
    limit: int = 5,
) -> tuple[SatelliteSolution, ...]:
    """Classe les meilleures constellations couvrant la charge en continu.

    Une solution par nombre de satellites est retenue, au rendement entier le
    plus faible qui satisfait la charge à chaque instant échantillonné. Le
    classement privilégie le prix total, puis le nombre de satellites, le
    rendement requis et enfin la puissance maximale.

    Args:
        study: Statistiques des constellations testées par
            ``study_satellite_counts``.
        config: Paramètres de consommation et hypothèses de coût.
        limit: Nombre maximal de solutions à retourner.

    Returns:
        Jusqu'à ``limit`` solutions réalisables, triées du meilleur au moins bon.

    Raises:
        ValueError: Si ``limit`` n'est pas strictement positif.
    """
    if limit < 1:
        raise ValueError("La limite de solutions doit être positive.")

    # Recherche du rendement entier minimal viable pour chaque constellation.
    efficiencies = np.arange(1, 101, dtype=np.int64)
    candidates: list[SatelliteSolution] = []
    for satellite_count, minimum_power, average_power, maximum_power in zip(
        study.tested_satellite_count,
        study.minimum_power_at_full_efficiency_kw,
        study.average_power_at_full_efficiency_kw,
        study.maximum_power_at_full_efficiency_kw,
        strict=True,
    ):
        powers_by_efficiency = minimum_power * efficiencies / 100.0
        feasible_efficiencies = np.flatnonzero(
            powers_by_efficiency >= config.base_load_kw
        )
        if feasible_efficiencies.size == 0:
            continue

        # Enregistrement de la solution avec ses statistiques mises à l'échelle.
        efficiency_percent = int(efficiencies[feasible_efficiencies[0]])
        power_scale = efficiency_percent / 100.0
        candidate_count = int(satellite_count)
        candidates.append(
            SatelliteSolution(
                satellite_count=candidate_count,
                efficiency_percent=efficiency_percent,
                unit_price=config.satellite_unit_price,
                total_price=config.satellite_unit_price * candidate_count,
                minimum_power_kw=float(minimum_power * power_scale),
                average_power_kw=float(average_power * power_scale),
                maximum_power_kw=float(maximum_power * power_scale),
            )
        )

    # Classement par coût, puis application de la limite demandée.
    candidates.sort(
        key=lambda candidate: (
            candidate.total_price,
            candidate.satellite_count,
            candidate.efficiency_percent,
            -candidate.maximum_power_kw,
        )
    )
    return tuple(candidates[:limit])
