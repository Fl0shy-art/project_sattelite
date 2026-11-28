"""Création du graphe de puissance et d'énergie."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from lunar_power.config import SimulationConfig
from lunar_power.efficiency import EfficiencyStudy, SatelliteCountStudy
from lunar_power.simulation import SimulationResult


def write_plot(
    result: SimulationResult,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Enregistre la puissance instantanée et l'énergie cumulée."""
    time_hours = result.times_seconds / 3_600.0
    figure, (power_axis, energy_axis) = plt.subplots(
        2,
        1,
        figsize=(11, 8),
        sharex=True,
        constrained_layout=True,
    )

    power_axis.plot(time_hours, result.total_power_kw, color="#1B365D")
    power_axis.axhline(
        config.target_power_kw,
        color="#C0392B",
        linestyle="--",
        label=f"Cible : {config.target_power_kw:g} kW",
    )
    power_axis.set_ylabel("Puissance (kW)")
    power_axis.set_title("Production solaire estimée au pôle Sud lunaire")
    power_axis.grid(True, linestyle=":", alpha=0.6)
    power_axis.legend()

    energy_axis.plot(
        time_hours,
        result.cumulative_energy_kwh,
        color="#27864B",
    )
    energy_axis.set_xlabel("Temps (heures)")
    energy_axis.set_ylabel("Énergie cumulée (kWh)")
    energy_axis.grid(True, linestyle=":", alpha=0.6)

    figure.savefig(path, dpi=160)
    plt.close(figure)


def write_efficiency_plot(
    study: EfficiencyStudy,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Enregistre la puissance disponible en fonction du rendement global."""
    figure, axis = plt.subplots(figsize=(10, 6), constrained_layout=True)
    efficiencies = study.efficiencies_percent
    axis.fill_between(
        efficiencies,
        study.minimum_power_kw,
        study.maximum_power_kw,
        color="#8DB3D3",
        alpha=0.25,
        label="Plage min.-max.",
    )
    axis.plot(
        efficiencies,
        study.minimum_power_kw,
        color="#1B365D",
        linewidth=2,
        label="Puissance minimale",
    )
    axis.plot(
        efficiencies,
        study.average_power_kw,
        color="#27864B",
        linewidth=1.5,
        label="Puissance moyenne",
    )
    axis.axhline(
        config.target_power_kw,
        color="#C0392B",
        linestyle="--",
        label=f"Cible : {config.target_power_kw:g} kW",
    )
    if study.minimum_required_percent is not None:
        axis.axvline(
            study.minimum_required_percent,
            color="#C0392B",
            linestyle=":",
            label=f"Seuil calculé : {study.minimum_required_percent:.2f} %",
        )
    if study.optimal_efficiency_percent is not None:
        axis.scatter(
            [study.optimal_efficiency_percent],
            [
                study.minimum_power_kw[
                    study.optimal_efficiency_percent - 1
                ]
            ],
            color="#C0392B",
            zorder=3,
            label=f"Minimum entier : {study.optimal_efficiency_percent} %",
        )

    axis.set_xlim(1, 100)
    axis.set_xlabel("Rendement global (%)")
    axis.set_ylabel("Puissance (kW)")
    axis.set_title("Sensibilité de la production au rendement global")
    axis.grid(True, linestyle=":", alpha=0.6)
    axis.legend()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def write_satellite_count_plot(
    study: SatelliteCountStudy,
    path: Path,
) -> None:
    """Enregistre le nombre minimal de satellites pour chaque rendement."""
    counts = study.minimum_satellite_count.astype(float)
    counts[counts == 0] = float("nan")

    figure, axis = plt.subplots(figsize=(10, 6), constrained_layout=True)
    axis.step(
        study.efficiencies_percent,
        counts,
        where="post",
        color="#1B365D",
        linewidth=2,
    )
    axis.set_xlim(1, 100)
    axis.set_xlabel("Rendement global (%)")
    axis.set_ylabel("Nombre minimal de satellites")
    axis.set_title("Satellites requis pour garantir 200 kW en continu")
    axis.grid(True, linestyle=":", alpha=0.6)
    axis.yaxis.set_major_locator(MaxNLocator(integer=True))
    axis.text(
        0.99,
        0.98,
        f"Recherche jusqu'à {study.tested_satellite_count[-1]} satellites",
        transform=axis.transAxes,
        horizontalalignment="right",
        verticalalignment="top",
    )
    figure.savefig(path, dpi=160)
    plt.close(figure)
