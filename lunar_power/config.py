"""Paramètres physiques et hypothèses de la simulation."""

from __future__ import annotations

from dataclasses import dataclass
import math


SECONDS_PER_DAY = 86_400
GRAVITATIONAL_CONSTANT = 6.67430e-11
MOON_MASS_KG = 7.342e22
MOON_RADIUS_M = 1.7374e6
SUN_SYNODIC_PERIOD_DAYS = 29.53059
SATELLITE_MASS_TONNES = 2_000.0
LAUNCH_PRICE_PER_TONNE = 1_500_000.0


def satellite_orbits(satellite_count: int) -> tuple[tuple[float, float], ...]:
    """Construit les plans polaires et phases initiales des satellites.

    Les satellites sont répartis aussi uniformément que possible entre les
    plans RAAN 0° et 90°. Le premier plan reçoit un décalage initial nul ; le
    second est décalé d'une demi-période de répartition.

    Args:
        satellite_count: Nombre entier de satellites à répartir.

    Returns:
        Couples ``(RAAN, anomalie initiale)`` en radians.

    Raises:
        ValueError: Si aucun satellite n'est demandé.
    """
    if satellite_count < 1:
        raise ValueError("Il faut au moins un satellite.")

    # Répartition du nombre de satellites entre les deux plans orbitaux.
    first_plane_count = (satellite_count + 1) // 2
    second_plane_count = satellite_count // 2

    # Placement régulier des satellites dans le premier plan.
    orbits = [
        (0.0, 2 * math.pi * index / first_plane_count)
        for index in range(first_plane_count)
    ]

    # Décalage d'une demi-phase dans le second plan, s'il est utilisé.
    if second_plane_count:
        orbits.extend(
            (
                math.pi / 2,
                2 * math.pi * index / second_plane_count
                + math.pi / second_plane_count,
            )
            for index in range(second_plane_count)
        )
    return tuple(orbits)


@dataclass(frozen=True)
class SimulationConfig:
    """Paramètres de mission et hypothèses du modèle.

    ``system_efficiency`` est un ratio entre 0 et 1 appliqué à la puissance
    électrique calculée ; ``base_load_kw`` représente la consommation constante
    de la base et ``satellite_count`` peut varier indépendamment.
    """

    duration_days: int = 28
    time_step_seconds: int = 300
    satellite_count: int = 8
    altitude_m: float = 1_000_000.0
    minimum_elevation_deg: float = 15.0
    solar_irradiance_w_m2: float = 1_361.0
    mirror_area_m2: float = 1_600.0
    mirror_reflectivity: float = 0.85
    panel_area_m2: float = 602.0
    panel_specific_power_w_m2: float = 332.0
    system_efficiency: float = 1.0
    base_load_kw: float = 200.0
    solar_declination_deg: float = 1.54

    def __post_init__(self) -> None:
        """Refuse les valeurs incompatibles avec la grille ou le modèle."""
        # Vérification que tous les paramètres décimaux sont finis.
        floating_point_fields = (
            "altitude_m",
            "minimum_elevation_deg",
            "solar_irradiance_w_m2",
            "mirror_area_m2",
            "mirror_reflectivity",
            "panel_area_m2",
            "panel_specific_power_w_m2",
            "system_efficiency",
            "base_load_kw",
            "solar_declination_deg",
        )
        for field_name in floating_point_fields:
            if not math.isfinite(getattr(self, field_name)):
                raise ValueError(f"{field_name} doit être une valeur finie.")

        # Validation de la durée, du pas de temps et du nombre de satellites.
        if self.duration_days <= 0:
            raise ValueError("La durée doit être strictement positive.")
        if self.time_step_seconds <= 0:
            raise ValueError("Le pas de temps doit être strictement positif.")
        if self.satellite_count < 1:
            raise ValueError("Il faut au moins un satellite.")
        duration_seconds = self.duration_days * SECONDS_PER_DAY
        if duration_seconds % self.time_step_seconds:
            raise ValueError(
                "La durée totale doit être divisible par le pas de temps."
            )

        # Validation des dimensions et paramètres physiques.
        if (
            self.altitude_m <= 0
            or self.mirror_area_m2 <= 0
            or self.panel_area_m2 <= 0
        ):
            raise ValueError(
                "L'altitude, le miroir et la surface des panneaux doivent être positifs."
            )
        if self.solar_irradiance_w_m2 <= 0:
            raise ValueError("L'irradiance solaire doit être positive.")
        if not 0 <= self.mirror_reflectivity <= 1:
            raise ValueError("La réflectivité doit être comprise entre 0 et 1.")
        if not 0 < self.panel_specific_power_w_m2 <= self.solar_irradiance_w_m2:
            raise ValueError(
                "La puissance surfacique des panneaux doit être positive et "
                "ne pas dépasser l'irradiance solaire."
            )

        # Validation des angles, rendements et exigences de la base.
        if not 0 <= self.minimum_elevation_deg <= 90:
            raise ValueError("L'élévation minimale doit être comprise entre 0 et 90°.")
        if not 0 <= self.system_efficiency <= 1:
            raise ValueError("Le rendement global doit être compris entre 0 et 1.")
        if self.base_load_kw <= 0:
            raise ValueError("La consommation de la base doit être positive.")

    @property
    def panel_conversion_efficiency(self) -> float:
        """Rendement électrique dérivé de la puissance surfacique nominale."""
        return self.panel_specific_power_w_m2 / self.solar_irradiance_w_m2

    @property
    def panel_rated_power_kw(self) -> float:
        """Puissance nominale théorique du champ PV, sans l'imposer comme plafond."""
        return self.panel_area_m2 * self.panel_specific_power_w_m2 / 1_000.0

    @property
    def satellite_unit_price(self) -> float:
        """Prix estimé d'un satellite selon sa masse et le tarif de lancement."""
        return SATELLITE_MASS_TONNES * LAUNCH_PRICE_PER_TONNE
