"""Calcul des positions, de la visibilité et de la production estimée."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from lunar_power.config import (
    GRAVITATIONAL_CONSTANT,
    MOON_MASS_KG,
    MOON_RADIUS_M,
    SECONDS_PER_DAY,
    SUN_SYNODIC_PERIOD_DAYS,
    SimulationConfig,
    satellite_orbits,
)

FloatArray = NDArray[np.float64]
BoolArray = NDArray[np.bool_]

_SOUTH_POLE_M: FloatArray = np.array((0.0, 0.0, -MOON_RADIUS_M))
_SOUTH_POLE_NORMAL: FloatArray = np.array((0.0, 0.0, -1.0))


@dataclass(frozen=True)
class _SatelliteActivity:
    """Géométrie et états calculés pour chaque satellite et instant."""

    positions_m: FloatArray
    elevations_deg: FloatArray
    azimuths_deg: FloatArray
    illuminated: BoolArray
    visible: BoolArray


@dataclass(frozen=True)
class SimulationResult:
    """Résultats horodatés de la simulation, avec les axes satellite et espace.

    Les tableaux de positions ont la forme ``(instants, satellites, 3)``.
    Les tableaux d'état, de puissance et d'énergie par satellite ont la forme
    ``(instants, satellites)``. Les séries de consommation sont indexées par
    instant.
    """

    times_seconds: FloatArray
    positions_m: FloatArray
    elevations_deg: FloatArray
    azimuths_deg: FloatArray
    illuminated: BoolArray
    visible: BoolArray
    power_by_satellite_at_full_efficiency_kw: FloatArray
    power_by_satellite_kw: FloatArray
    energy_by_satellite_kwh: FloatArray
    cumulative_energy_by_satellite_kwh: FloatArray
    consumption_power_kw: FloatArray
    energy_consumed_by_interval_kwh: FloatArray
    cumulative_consumed_energy_kwh: FloatArray
    unit_price_satellite: float

    @property
    def active(self) -> BoolArray:
        """Indique les satellites éclairés et visibles à chaque instant."""
        return self.illuminated & self.visible

    @property
    def total_power_kw(self) -> FloatArray:
        """Somme la puissance de tous les satellites à chaque instant (kW)."""
        return self.power_by_satellite_kw.sum(axis=1)

    @property
    def cumulative_energy_kwh(self) -> FloatArray:
        """Somme l'énergie cumulée fournie par l'ensemble de la constellation."""
        return self.cumulative_energy_by_satellite_kwh.sum(axis=1)

    @property
    def net_power_kw(self) -> FloatArray:
        """Puissance produite moins la consommation de la base."""
        return self.total_power_kw - self.consumption_power_kw

    @property
    def unmet_power_kw(self) -> FloatArray:
        """Puissance manquante lorsque la production ne couvre pas la charge."""
        return np.maximum(-self.net_power_kw, 0.0)


def _sample_times(config: SimulationConfig) -> FloatArray:
    """Construit la grille temporelle inclusive de zéro à la fin de mission."""
    duration_seconds = config.duration_days * SECONDS_PER_DAY
    return np.arange(
        0,
        duration_seconds + config.time_step_seconds,
        config.time_step_seconds,
        dtype=np.float64,
    )


def _sun_directions(
    times_seconds: FloatArray,
    declination_deg: float,
) -> FloatArray:
    """Retourne la direction solaire unitaire pour chaque instant échantillonné."""
    phase = 2 * np.pi * times_seconds / (SUN_SYNODIC_PERIOD_DAYS * SECONDS_PER_DAY)
    declination = np.radians(declination_deg)
    directions = np.column_stack(
        (
            np.cos(declination) * np.cos(phase),
            np.cos(declination) * np.sin(phase),
            np.sin(declination) * np.sin(phase),
        )
    )
    return directions / np.linalg.norm(directions, axis=1, keepdims=True)


def _satellite_positions(
    times_seconds: FloatArray,
    config: SimulationConfig,
) -> FloatArray:
    """Calcule les positions des satellites sur leurs orbites circulaires.

    Returns:
        Tableau de positions en mètres de forme ``(instants, satellites, 3)``.
    """
    # Calcul du rayon orbital, de la vitesse angulaire et des phases initiales.
    orbital_radius = MOON_RADIUS_M + config.altitude_m
    angular_velocity = np.sqrt(
        GRAVITATIONAL_CONSTANT * MOON_MASS_KG / orbital_radius**3
    )
    orbits = satellite_orbits(config.satellite_count)
    raan = np.array([orbit[0] for orbit in orbits])
    initial_anomaly = np.array([orbit[1] for orbit in orbits])
    anomaly = initial_anomaly[None, :] + angular_velocity * times_seconds[:, None]

    # Conversion des anomalies en coordonnées cartésiennes.
    x = orbital_radius * np.cos(anomaly) * np.cos(raan)[None, :]
    y = orbital_radius * np.cos(anomaly) * np.sin(raan)[None, :]
    z = orbital_radius * np.sin(anomaly)
    return np.stack((x, y, z), axis=-1)


def _visibility(
    positions_m: FloatArray,
    minimum_elevation_deg: float,
) -> tuple[FloatArray, FloatArray, BoolArray]:
    """Calcule l'élévation, l'azimut et la visibilité depuis le site.

    Returns:
        Élévations et azimuts en degrés, puis masque de visibilité, tous de
        forme ``(instants, satellites)``.
    """
    # Calcul de la direction d'observation et de la distance au site.
    line_of_sight = positions_m - _SOUTH_POLE_M
    distance = np.linalg.norm(line_of_sight, axis=-1)

    # Détermination des angles et application du seuil de visibilité.
    sin_elevation = np.einsum("tij,j->ti", line_of_sight, _SOUTH_POLE_NORMAL)
    sin_elevation = np.clip(sin_elevation / distance, -1.0, 1.0)
    elevations_deg = np.degrees(np.arcsin(sin_elevation))
    azimuths_deg = (
        np.degrees(np.arctan2(line_of_sight[..., 1], line_of_sight[..., 0]))
        + 360.0
    ) % 360.0
    return elevations_deg, azimuths_deg, elevations_deg >= minimum_elevation_deg


def _illumination(
    positions_m: FloatArray,
    times_seconds: FloatArray,
    declination_deg: float,
) -> BoolArray:
    """Détecte l'éclairage avec l'approximation d'une ombre lunaire cylindrique."""
    # Projection sur l'axe solaire pour distinguer l'avant et l'arrière de la Lune.
    sun = _sun_directions(times_seconds, declination_deg)
    projection = np.einsum("tij,tj->ti", positions_m, sun)

    # Un satellite est éclairé s'il est devant la Lune ou hors de son ombre.
    perpendicular = positions_m - projection[..., None] * sun[:, None, :]
    distance_from_shadow_axis = np.linalg.norm(perpendicular, axis=-1)
    return (projection >= 0.0) | (distance_from_shadow_axis >= MOON_RADIUS_M)


def _satellite_activity(
    times_seconds: FloatArray,
    config: SimulationConfig,
) -> _SatelliteActivity:
    """Calcule la géométrie et les états de fonctionnement.

    Returns:
        Géométrie, éclairement et visibilité sous forme de champs nommés.
    """
    # Calcul de la géométrie orbitale, puis des états vus depuis le site.
    positions_m = _satellite_positions(times_seconds, config)
    elevations_deg, azimuths_deg, visible = _visibility(
        positions_m,
        config.minimum_elevation_deg,
    )
    illuminated = _illumination(
        positions_m,
        times_seconds,
        config.solar_declination_deg,
    )
    return _SatelliteActivity(
        positions_m=positions_m,
        elevations_deg=elevations_deg,
        azimuths_deg=azimuths_deg,
        illuminated=illuminated,
        visible=visible,
    )


def _power_potential_at_full_efficiency(
    positions_m: FloatArray,
    times_seconds: FloatArray,
    elevations_deg: FloatArray,
    active: BoolArray,
    config: SimulationConfig,
) -> FloatArray:
    """Estime la puissance PV par satellite avant les pertes globales."""
    # Calcul des directions entre satellites et site lunaire.
    line_of_sight_to_site = _SOUTH_POLE_M - positions_m
    satellite_distance = np.linalg.norm(line_of_sight_to_site, axis=-1)
    satellite_to_site = line_of_sight_to_site / satellite_distance[..., None]
    site_to_satellite = -satellite_to_site

    # Orientation du panneau vers le satellite actif le plus haut.
    best_satellite = np.argmax(
        np.where(active, elevations_deg, -np.inf),
        axis=1,
    )
    has_active_satellite = active.any(axis=1)
    panel_normal = site_to_satellite[
        np.arange(len(times_seconds)),
        best_satellite,
    ]
    panel_normal[~has_active_satellite] = _SOUTH_POLE_NORMAL

    # Calcul de l'orientation solaire et des incidences du miroir et du panneau.
    sun_direction = _sun_directions(
        times_seconds,
        config.solar_declination_deg,
    )
    sun_direction_to_site = np.broadcast_to(
        sun_direction[:, None, :],
        satellite_to_site.shape,
    )
    cosine_mirror_incidence = np.sqrt(
        np.clip(
            (1.0 + np.einsum("tij,tij->ti", sun_direction_to_site, satellite_to_site))
            / 2.0,
            0.0,
            1.0,
        )
    )
    cosine_panel_incidence = np.maximum(
        np.einsum("tij,tj->ti", site_to_satellite, panel_normal),
        0.0,
    )

    # Calcul de la puissance électrique et exclusion des satellites inactifs.
    reflected_power_w = (
        config.solar_irradiance_w_m2
        * config.mirror_area_m2
        * config.mirror_reflectivity
        * cosine_mirror_incidence
    )
    electrical_power_kw = (
        reflected_power_w
        * cosine_panel_incidence
        * config.panel_conversion_efficiency
        / 1_000.0
    )
    return active * electrical_power_kw


def satellite_power_potential(
    config: SimulationConfig,
) -> tuple[BoolArray, FloatArray]:
    """Calcule les satellites actifs et leur puissance sans les pertes globales."""
    # Construction de la grille temporelle et calcul des états orbitaux.
    times_seconds = _sample_times(config)
    activity = _satellite_activity(times_seconds, config)
    active = activity.illuminated & activity.visible

    # Estimation de la puissance avant application du rendement global.
    power_potential = _power_potential_at_full_efficiency(
        activity.positions_m,
        times_seconds,
        activity.elevations_deg,
        active,
        config,
    )
    return active, power_potential


def active_satellite_counts(config: SimulationConfig) -> NDArray[np.int64]:
    """Retourne le nombre de satellites actifs à chaque instant.

    Cette voie légère évite de calculer les puissances et les énergies lors de
    la recherche du nombre de satellites requis.
    """
    times_seconds = _sample_times(config)
    activity = _satellite_activity(times_seconds, config)

    # Comptage des satellites à la fois éclairés et visibles.
    return np.count_nonzero(activity.illuminated & activity.visible, axis=1)


def simulate(config: SimulationConfig = SimulationConfig()) -> SimulationResult:
    """Simule les orbites et estime la puissance et l'énergie livrées.

    Args:
        config: Paramètres de la mission, de la constellation et du rendement.

    Returns:
        Résultats à chaque instant, incluant la position, la visibilité et
        l'énergie cumulée de chaque satellite.
    """
    # Calcul de la grille temporelle, de la géométrie et de l'activité.
    times_seconds = _sample_times(config)
    activity = _satellite_activity(times_seconds, config)
    active = activity.illuminated & activity.visible

    # Calcul de la puissance avant et après prise en compte du rendement.
    power_by_satellite_at_full_efficiency_kw = _power_potential_at_full_efficiency(
        activity.positions_m,
        times_seconds,
        activity.elevations_deg,
        active,
        config,
    )
    power_by_satellite_kw = (
        power_by_satellite_at_full_efficiency_kw * config.system_efficiency
    )

    # Intégration de la puissance pour obtenir l'énergie produite cumulée.
    interval_energy_kwh = np.zeros_like(power_by_satellite_kw)
    interval_duration_hours = np.diff(times_seconds) / 3_600.0
    interval_energy_kwh[1:] = (
        (power_by_satellite_kw[:-1] + power_by_satellite_kw[1:])
        * 0.5
        * interval_duration_hours[:, None]
    )
    cumulative_energy = np.cumsum(interval_energy_kwh, axis=0)

    # Calcul de la consommation constante et de son énergie cumulée.
    consumption_power_kw = np.full(
        times_seconds.shape,
        config.base_load_kw,
        dtype=np.float64,
    )
    energy_consumed_by_interval_kwh = np.zeros_like(times_seconds)
    energy_consumed_by_interval_kwh[1:] = (
        config.base_load_kw * interval_duration_hours
    )
    cumulative_consumed_energy_kwh = np.cumsum(
        energy_consumed_by_interval_kwh
    )

    # Assemblage des séries calculées dans l'objet résultat.
    return SimulationResult(
        times_seconds=times_seconds,
        positions_m=activity.positions_m,
        elevations_deg=activity.elevations_deg,
        azimuths_deg=activity.azimuths_deg,
        illuminated=activity.illuminated,
        visible=activity.visible,
        power_by_satellite_at_full_efficiency_kw=(
            power_by_satellite_at_full_efficiency_kw
        ),
        power_by_satellite_kw=power_by_satellite_kw,
        energy_by_satellite_kwh=interval_energy_kwh,
        cumulative_energy_by_satellite_kwh=cumulative_energy,
        consumption_power_kw=consumption_power_kw,
        energy_consumed_by_interval_kwh=energy_consumed_by_interval_kwh,
        cumulative_consumed_energy_kwh=cumulative_consumed_energy_kwh,
        unit_price_satellite=config.satellite_unit_price,
    )
