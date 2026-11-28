"""Création du graphe de puissance et d'énergie."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.ticker import FuncFormatter, MaxNLocator, MultipleLocator

from lunar_power.config import SimulationConfig
from lunar_power.efficiency import EfficiencyStudy, SatelliteCountStudy
from lunar_power.simulation import SimulationResult


def _format_number(value: float, decimals: int = 0) -> str:
    """Formate un nombre avec séparateur français des milliers et décimales."""
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", " ").replace(".", ",")


def _style_axis(axis: Axes) -> None:
    """Applique une grille discrète et un fond cohérent aux graphiques."""
    axis.set_facecolor("#FBFCFE")
    axis.grid(True, color="#D9E1EA", linestyle=":", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)


def write_plot(
    result: SimulationResult,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Enregistre la plage quotidienne de puissance et l'énergie cumulée.

    Les min./moy./max. du graphe sont regroupés par jour pour rester lisibles.
    Le classeur conserve tous les échantillons au pas de temps d'origine.

    Args:
        result: Séries temporelles complètes de la constellation sélectionnée.
        config: Consommation à afficher sur la courbe de puissance.
        path: Chemin du PNG à créer.
    """
    time_days = result.times_seconds / 86_400.0
    total_power = result.total_power_kw
    coverage = (total_power >= config.base_load_kw).mean() * 100.0
    day_index = np.minimum(
        np.floor(time_days).astype(np.int64),
        config.duration_days - 1,
    )
    day_centers = np.arange(config.duration_days, dtype=np.float64) + 0.5
    daily_minimum = np.empty(config.duration_days, dtype=np.float64)
    daily_average = np.empty(config.duration_days, dtype=np.float64)
    daily_maximum = np.empty(config.duration_days, dtype=np.float64)
    for day in range(config.duration_days):
        samples = total_power[day_index == day]
        if samples.size == 0:
            samples = np.array(
                [
                    np.interp(
                        (day + 0.5) * 86_400.0,
                        result.times_seconds,
                        total_power,
                    )
                ]
            )
        daily_minimum[day] = samples.min()
        daily_average[day] = samples.mean()
        daily_maximum[day] = samples.max()

    day_boundaries = np.arange(config.duration_days + 1, dtype=np.float64)
    cumulative_energy_at_boundaries = np.interp(
        day_boundaries * 86_400.0,
        result.times_seconds,
        result.cumulative_energy_kwh,
    )
    cumulative_consumed_energy_at_boundaries = np.interp(
        day_boundaries * 86_400.0,
        result.times_seconds,
        result.cumulative_consumed_energy_kwh,
    )
    figure, (power_axis, energy_axis) = plt.subplots(
        2,
        1,
        figsize=(12, 8),
        sharex=True,
        constrained_layout=True,
    )

    power_axis.fill_between(
        day_centers,
        daily_minimum,
        daily_maximum,
        color="#8DB3D3",
        alpha=0.36,
        label="Plage quotidienne min.–max.",
    )
    power_axis.plot(
        day_centers,
        daily_average,
        color="#17365D",
        marker="o",
        markersize=3,
        linewidth=1.6,
        label="Moyenne quotidienne",
    )
    power_axis.axhline(
        float(total_power.mean()),
        color="#27864B",
        linestyle=":",
        linewidth=1.5,
        label=f"Moyenne globale : {_format_number(float(total_power.mean()), 1)} kW",
    )
    power_axis.axhline(
        config.base_load_kw,
        color="#C0392B",
        linestyle="--",
        linewidth=1.6,
        label=f"Consommation de base : {_format_number(config.base_load_kw)} kW",
    )
    power_axis.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: _format_number(value))
    )
    power_axis.yaxis.set_major_locator(MaxNLocator(nbins=7))
    power_axis.set_ylim(bottom=0)
    power_axis.set_ylabel("Puissance (kW)")
    power_axis.set_title("Puissance solaire estimée au pôle Sud lunaire")
    power_axis.legend(loc="upper right", frameon=False)
    power_axis.text(
        0.012,
        0.96,
        (
            f"Min. {_format_number(float(total_power.min()), 1)} kW   "
            f"Moy. {_format_number(float(total_power.mean()), 1)} kW   "
            f"Max. {_format_number(float(total_power.max()), 1)} kW\n"
            f"Demande satisfaite : {_format_number(float(coverage), 1)} %"
        ),
        transform=power_axis.transAxes,
        verticalalignment="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": "white", "alpha": 0.9},
    )

    energy_axis.plot(
        day_boundaries,
        cumulative_energy_at_boundaries,
        color="#27864B",
        linewidth=1.8,
        label="Énergie produite",
    )
    energy_axis.plot(
        day_boundaries,
        cumulative_consumed_energy_at_boundaries,
        color="#C0392B",
        linewidth=1.8,
        label="Énergie consommée",
    )
    energy_axis.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: _format_number(value))
    )
    energy_axis.yaxis.set_major_locator(MaxNLocator(nbins=6))
    energy_axis.xaxis.set_major_locator(MaxNLocator(nbins=8))
    energy_axis.set_ylim(bottom=0)
    energy_axis.set_xlabel("Temps (jours)")
    energy_axis.set_ylabel("Énergie cumulée (kWh)")
    energy_axis.legend(loc="upper left", frameon=False)
    energy_axis.text(
        0.99,
        0.04,
        (
            f"Produite : {_format_number(float(result.cumulative_energy_kwh[-1]), 1)} kWh\n"
            "Consommée : "
            f"{_format_number(float(result.cumulative_consumed_energy_kwh[-1]), 1)} kWh"
        ),
        transform=energy_axis.transAxes,
        horizontalalignment="right",
        verticalalignment="bottom",
        fontsize=9,
    )
    _style_axis(power_axis)
    _style_axis(energy_axis)

    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def write_efficiency_plot(
    study: EfficiencyStudy,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Trace les puissances min./moy./max. pour les rendements 1–100 %.

    Args:
        study: Résultats du balayage de rendement.
        config: Consommation de base et paramètres associés.
        path: Chemin du PNG à créer.
    """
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
        config.base_load_kw,
        color="#C0392B",
        linestyle="--",
        label=f"Demande : {_format_number(config.base_load_kw)} kW",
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
    axis.set_ylim(bottom=0)
    axis.xaxis.set_major_locator(MultipleLocator(10))
    axis.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: _format_number(value))
    )
    axis.yaxis.set_major_locator(MaxNLocator(nbins=7))
    axis.set_xlabel("Rendement global (%)")
    axis.set_ylabel("Puissance (kW)")
    axis.set_title("Sensibilité de la production au rendement global")
    axis.legend(frameon=True, facecolor="white", framealpha=0.92)
    _style_axis(axis)
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def write_satellite_count_plot(
    study: SatelliteCountStudy,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Trace le minimum de satellites requis en fonction du rendement.

    Args:
        study: Résultats de la recherche de constellations minimales.
        config: Consommation de base du modèle.
        path: Chemin du PNG à créer.
    """
    counts = study.minimum_satellite_count.astype(float)
    counts[counts == 0] = float("nan")

    figure, axis = plt.subplots(figsize=(11, 6.5), constrained_layout=True)
    axis.step(
        study.efficiencies_percent,
        counts,
        where="post",
        color="#17365D",
        linewidth=2.2,
    )
    axis.set_xlim(0, 100)
    axis.set_ylim(bottom=0)
    axis.xaxis.set_major_locator(MultipleLocator(10))
    axis.set_xlabel("Rendement global (%)")
    axis.set_ylabel("Nombre minimal de satellites")
    axis.set_title(
        "Satellites nécessaires pour garantir "
        f"{_format_number(config.base_load_kw)} kW en continu"
    )
    axis.yaxis.set_major_locator(MaxNLocator(integer=True))
    _style_axis(axis)

    key_efficiencies = (1, 10, 100)
    key_counts = []
    for efficiency in key_efficiencies:
        satellite_count = int(study.minimum_satellite_count[efficiency - 1])
        count_label = (
            str(satellite_count)
            if satellite_count
            else f">{study.tested_satellite_count[-1]}"
        )
        key_counts.append(f"{efficiency} % : {count_label}")
    axis.text(
        0.02,
        0.97,
        "Minimum requis — " + "   |   ".join(key_counts),
        transform=axis.transAxes,
        verticalalignment="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": "white", "alpha": 0.92},
    )
    axis.text(
        0.99,
        0.03,
        f"Recherche effectuée jusqu'à {study.tested_satellite_count[-1]} satellites",
        transform=axis.transAxes,
        horizontalalignment="right",
        verticalalignment="bottom",
        fontsize=8,
    )
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)
