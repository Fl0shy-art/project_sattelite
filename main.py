"""Point d'entrée de la simulation lunaire."""

from __future__ import annotations

import argparse
from pathlib import Path

from lunar_power.config import SimulationConfig
from lunar_power.economics import top_satellite_solutions
from lunar_power.efficiency import study_efficiency, study_satellite_counts
from lunar_power.excel import write_workbook
from lunar_power.plot import (
    write_efficiency_plot,
    write_orbit_plot,
    write_plot,
    write_satellite_count_plot,
    write_top_solutions_plot,
)
from lunar_power.simulation import simulate


def parse_args() -> argparse.Namespace:
    """Construit et analyse les options de ligne de commande."""
    # Déclaration des options et de leurs valeurs par défaut.
    parser = argparse.ArgumentParser(
        description=(
            "Simule la production des satellites miroirs et la consommation "
            "constante d'une base lunaire."
        )
    )
    parser.add_argument("--days", type=int, default=28, help="Durée (28 jours par défaut).")
    parser.add_argument(
        "--satellites",
        type=int,
        default=8,
        help="Nombre de satellites de la simulation (8 par défaut).",
    )
    parser.add_argument(
        "--base-load-kw",
        type=float,
        default=200.0,
        help="Consommation constante de la base en kW (200 par défaut).",
    )
    parser.add_argument(
        "--max-satellites",
        type=int,
        default=128,
        help="Limite de la recherche du minimum (128 par défaut).",
    )
    parser.add_argument(
        "--step-seconds",
        type=int,
        default=300,
        help="Pas de temps en secondes (300 par défaut).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Dossier de sortie (output par défaut).",
    )
    return parser.parse_args()


def main() -> None:
    """Lance les analyses et produit les graphes et le classeur de résultats."""
    # Lecture des options et construction de la configuration de mission.
    args = parse_args()
    config = SimulationConfig(
        duration_days=args.days,
        time_step_seconds=args.step_seconds,
        satellite_count=args.satellites,
        base_load_kw=args.base_load_kw,
    )

    # Exécution de la simulation et des études associées.
    result = simulate(config)
    efficiency_study = study_efficiency(result, config)
    satellite_count_study = study_satellite_counts(
        config,
        maximum_satellites=max(args.max_satellites, args.satellites),
    )
    top_solutions = top_satellite_solutions(satellite_count_study, config)

    # Préparation des chemins puis génération des fichiers de résultats.
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plot_path = args.output_dir / "production_lunaire.png"
    efficiency_plot_path = args.output_dir / "rendement_vs_puissance.png"
    satellite_count_plot_path = (
        args.output_dir / "nombre_satellites_vs_rendement.png"
    )
    top_solutions_plot_path = args.output_dir / "top_5_solutions.png"
    orbit_plot_path = args.output_dir / "orbites_3d.png"
    workbook_path = args.output_dir / "simulation_lunaire.xlsx"
    write_plot(result, config, plot_path)
    write_efficiency_plot(efficiency_study, config, efficiency_plot_path)
    write_satellite_count_plot(
        satellite_count_study,
        config,
        satellite_count_plot_path,
    )
    write_top_solutions_plot(top_solutions, top_solutions_plot_path)
    write_orbit_plot(result, config, orbit_plot_path)
    write_workbook(
        result,
        config,
        efficiency_study,
        satellite_count_study,
        workbook_path,
        top_solutions,
    )

    # Affichage des indicateurs de production et de consommation.
    print(f"Puissance moyenne : {result.total_power_kw.mean():.1f} kW")
    print(f"Puissance minimale : {result.total_power_kw.min():.1f} kW")
    print(f"Énergie totale : {result.cumulative_energy_kwh[-1]:.1f} kWh")
    print(f"Consommation de la base : {config.base_load_kw:.1f} kW")
    print(
        "Énergie consommée : "
        f"{result.cumulative_consumed_energy_kwh[-1]:.1f} kWh"
    )
    print(
        "Bilan net production-consommation : "
        f"{result.cumulative_energy_kwh[-1] - result.cumulative_consumed_energy_kwh[-1]:.1f} "
        "kWh"
    )
    print(
        "Temps où la demande est satisfaite : "
        f"{(result.total_power_kw >= config.base_load_kw).mean() * 100:.1f} %"
    )

    # Résumé des seuils de rendement et du nombre de satellites requis.
    for efficiency_percent in (1, 10, 100):
        required = satellite_count_study.minimum_satellite_count[
            efficiency_percent - 1
        ]
        if required:
            print(
                f"Satellites minimum à {efficiency_percent} % : {required}"
            )
        else:
            print(
                f"Minimum à {efficiency_percent} % non trouvé jusqu'à "
                f"{satellite_count_study.tested_satellite_count[-1]} satellites."
            )

    # Affichage des limites de couverture, puis des chemins générés.
    if efficiency_study.minimum_required_percent is None:
        print("Aucun rendement ne couvre la demande en continu.")
    elif efficiency_study.optimal_efficiency_percent is None:
        print("La demande est impossible à couvrir à 100 % de rendement.")
    else:
        print(
            "Rendement minimal théorique requis : "
            f"{efficiency_study.minimum_required_percent:.2f} %"
        )
        print(
            "Rendement entier minimal couvrant la demande en continu : "
            f"{efficiency_study.optimal_efficiency_percent} %"
        )
    print(f"Graphe : {plot_path}")
    print(f"Étude du rendement : {efficiency_plot_path}")
    print(f"Nombre de satellites requis : {satellite_count_plot_path}")
    print(f"Top 5 des solutions : {top_solutions_plot_path}")
    print(f"Orbites 3D : {orbit_plot_path}")
    print(f"Classeur : {workbook_path}")


if __name__ == "__main__":
    main()