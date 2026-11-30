"""Création du graphe de puissance et d'énergie."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.ticker import FuncFormatter, MaxNLocator, MultipleLocator

from lunar_power.config import MOON_RADIUS_M, SimulationConfig
from lunar_power.economics import SatelliteSolution
from lunar_power.efficiency import EfficiencyStudy, SatelliteCountStudy
from lunar_power.simulation import SimulationResult


def _format_number(value: float, decimals: int = 0) -> str:
    """Formate un nombre avec virgule des milliers et décimales."""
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
    # Préparation des séries de puissance et des statistiques par jour.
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

    # Rééchantillonnage de l'énergie cumulée aux frontières des jours.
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
    # Création des axes dédiés à la puissance et à l'énergie.
    figure, (power_axis, energy_axis) = plt.subplots(
        2,
        1,
        figsize=(12, 8),
        sharex=True,
        constrained_layout=True,
    )

    # Tracé de la plage de puissance, des moyennes et de la demande.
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

    # Tracé des énergies cumulées produite et consommée.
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

    # Enregistrement du graphique et libération de la figure.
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
    # Création du graphique et récupération des rendements étudiés.
    figure, axis = plt.subplots(figsize=(10, 6), constrained_layout=True)
    efficiencies = study.efficiencies_percent

    # Tracé des plages et courbes de puissance ainsi que de la demande.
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

    # Ajout conditionnel des seuils réalisables à la visualisation.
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

    # Mise en forme des axes, puis sauvegarde du graphique.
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
    # Préparation des résultats : zéro indique une constellation non trouvée.
    counts = study.minimum_satellite_count.astype(float)
    counts[counts == 0] = float("nan")

    # Tracé du minimum de satellites requis par rendement.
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

    # Annotation de quelques rendements de référence et de la limite testée.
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
    # Écriture du fichier image.
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def write_top_solutions_plot(
    solutions: tuple[SatelliteSolution, ...],
    path: Path,
) -> None:
    """Compare le prix et la puissance maximale des meilleures solutions."""
    # Création de la figure et gestion du cas sans solution réalisable.
    figure, axis = plt.subplots(figsize=(10, 6), constrained_layout=True)
    if not solutions:
        axis.text(
            0.5,
            0.5,
            "Aucune solution ne couvre la charge dans la limite testée.",
            horizontalalignment="center",
            verticalalignment="center",
            transform=axis.transAxes,
        )
        axis.set_axis_off()
    else:
        # Préparation des données et tracé des solutions disponibles.
        prices_millions = np.asarray(
            [solution.total_price / 1_000_000 for solution in solutions],
            dtype=np.float64,
        )
        maximum_powers = np.asarray(
            [solution.maximum_power_kw for solution in solutions],
            dtype=np.float64,
        )
        efficiencies = np.asarray(
            [solution.efficiency_percent for solution in solutions],
            dtype=np.float64,
        )
        scatter = axis.scatter(
            prices_millions,
            maximum_powers,
            c=efficiencies,
            cmap="viridis",
            s=80,
            edgecolors="white",
            linewidths=0.8,
        )
        for solution, price, power in zip(
            solutions,
            prices_millions,
            maximum_powers,
            strict=True,
        ):
            axis.annotate(
                f"{solution.satellite_count} sat. — {solution.efficiency_percent} %",
                (price, power),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=8,
            )
        colorbar = figure.colorbar(scatter, ax=axis)
        colorbar.set_label("Rendement minimal requis (%)")
        axis.set_xlabel("Prix total estimé (millions d'unités monétaires)")
        axis.set_ylabel("Puissance maximale (kW)")
        axis.set_title("Top des constellations couvrant la charge en continu")
        _style_axis(axis)

    # Enregistrement du graphique et libération de la figure.
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)


def write_orbit_plot(
    result: SimulationResult,
    config: SimulationConfig,
    path: Path,
) -> None:
    """Trace la Lune et les trajectoires 3D des satellites simulés."""
    # Conversion des positions et initialisation de la scène 3D.
    positions_km = result.positions_m / 1_000.0
    moon_radius_km = MOON_RADIUS_M / 1_000.0
    figure = plt.figure(figsize=(10, 8), constrained_layout=True)
    axis = figure.add_subplot(projection="3d")
    sphere_angles = np.linspace(0.0, 2.0 * np.pi, 32)
    polar_angles = np.linspace(0.0, np.pi, 24)
    # Construction et affichage de la Lune et du site d'observation.
    moon_x = moon_radius_km * np.outer(
        np.cos(sphere_angles),
        np.sin(polar_angles),
    )
    moon_y = moon_radius_km * np.outer(
        np.sin(sphere_angles),
        np.sin(polar_angles),
    )
    moon_z = moon_radius_km * np.outer(
        np.ones_like(sphere_angles),
        np.cos(polar_angles),
    )
    axis.plot_surface(
        moon_x,
        moon_y,
        moon_z,
        color="#C9D0D8",
        alpha=0.55,
        linewidth=0,
        shade=True,
    )
    axis.scatter(
        [0.0],
        [0.0],
        [-moon_radius_km],
        color="#202A35",
        marker="*",
        s=100,
        label="Pôle Sud lunaire",
    )

    # Tracé des orbites, positions finales et liaisons actives.
    colors = plt.get_cmap("tab20")(
        np.linspace(0.0, 1.0, config.satellite_count)
    )
    for satellite_index in range(config.satellite_count):
        x_km = positions_km[:, satellite_index, 0]
        y_km = positions_km[:, satellite_index, 1]
        z_km = positions_km[:, satellite_index, 2]
        color = colors[satellite_index]
        axis.plot(
            x_km,
            y_km,
            z_km,
            color=color,
            linewidth=1.2,
            label=f"Satellite {satellite_index + 1}",
        )
        axis.scatter(
            [x_km[-1]],
            [y_km[-1]],
            [z_km[-1]],
            color=[color],
            s=24,
        )
        if result.active[-1, satellite_index]:
            axis.plot(
                [x_km[-1], 0.0],
                [y_km[-1], 0.0],
                [z_km[-1], -moon_radius_km],
                color="#E5A900",
                linewidth=1.8,
            )

    # Réglage des limites et annotations avant la sauvegarde.
    extent_km = (moon_radius_km + config.altitude_m / 1_000.0) * 1.15
    axis.set_xlim(-extent_km, extent_km)
    axis.set_ylim(-extent_km, extent_km)
    axis.set_zlim(-extent_km, extent_km)
    axis.set_box_aspect((1, 1, 1))
    axis.set_xlabel("X (km)")
    axis.set_ylabel("Y (km)")
    axis.set_zlabel("Z (km)")
    axis.set_title("Orbites 3D et satellites actifs au pôle Sud lunaire")
    axis.legend(loc="upper left", fontsize=8)
    figure.savefig(path, dpi=220, facecolor="white")
    plt.close(figure)
