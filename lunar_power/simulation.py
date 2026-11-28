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


@dataclass(frozen=True)
class SimulationResult:
    """Résultats échantillonnés de la simulation."""

    times_seconds: FloatArray
    positions_m: FloatArray
    elevations_deg: FloatArray
    illuminated: BoolArray
    visible: BoolArray
    power_by_satellite_kw: FloatArray
    energy_by_satellite_kwh: FloatArray
    cumulative_energy_by_satellite_kwh: FloatArray

    @property
    def active(self) -> BoolArray:
        return self.illuminated & self.visible

    @property
    def total_power_kw(self) -> FloatArray:
        return self.power_by_satellite_kw.sum(axis=1)

    @property
    def cumulative_energy_kwh(self) -> FloatArray:
        return self.cumulative_energy_by_satellite_kwh.sum(axis=1)


def _sun_directions(
    times_seconds: FloatArray,
    declination_deg: float,
) -> FloatArray:
    """Retourne la direction solaire dans le repère lunaire simplifié."""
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
    """Calcule les orbites circulaires polaires de la constellation."""
    orbital_radius = MOON_RADIUS_M + config.altitude_m
    angular_velocity = np.sqrt(
        GRAVITATIONAL_CONSTANT * MOON_MASS_KG / orbital_radius**3
    )
    orbits = satellite_orbits(config.satellite_count)
    raan = np.array([orbit[0] for orbit in orbits])
    initial_anomaly = np.array([orbit[1] for orbit in orbits])
    anomaly = initial_anomaly[None, :] + angular_velocity * times_seconds[:, None]

    x = orbital_radius * np.cos(anomaly) * np.cos(raan)[None, :]
    y = orbital_radius * np.cos(anomaly) * np.sin(raan)[None, :]
    z = orbital_radius * np.sin(anomaly)
    return np.stack((x, y, z), axis=-1)


def _visibility(
    positions_m: FloatArray,
    minimum_elevation_deg: float,
) -> tuple[FloatArray, BoolArray]:
    """Calcule l'élévation depuis le pôle Sud et le masque de visibilité."""
    south_pole = np.array((0.0, 0.0, -MOON_RADIUS_M))
    south_pole_normal = np.array((0.0, 0.0, -1.0))
    line_of_sight = positions_m - south_pole
    distance = np.linalg.norm(line_of_sight, axis=-1)
    sin_elevation = np.einsum("tij,j->ti", line_of_sight, south_pole_normal)
    sin_elevation = np.clip(sin_elevation / distance, -1.0, 1.0)
    elevations_deg = np.degrees(np.arcsin(sin_elevation))
    return elevations_deg, elevations_deg >= minimum_elevation_deg


def _illumination(
    positions_m: FloatArray,
    times_seconds: FloatArray,
    declination_deg: float,
) -> BoolArray:
    """Détecte l'ombre lunaire en utilisant une ombre cylindrique simplifiée."""
    sun = _sun_directions(times_seconds, declination_deg)
    projection = np.einsum("tij,tj->ti", positions_m, sun)
    perpendicular = positions_m - projection[..., None] * sun[:, None, :]
    distance_from_shadow_axis = np.linalg.norm(perpendicular, axis=-1)
    return (projection >= 0.0) | (distance_from_shadow_axis >= MOON_RADIUS_M)


def simulate(config: SimulationConfig = SimulationConfig()) -> SimulationResult:
    """Simule la constellation et estime l'énergie livrée au pôle Sud."""
    duration_seconds = config.duration_days * SECONDS_PER_DAY
    times_seconds = np.arange(
        0,
        duration_seconds + config.time_step_seconds,
        config.time_step_seconds,
        dtype=np.float64,
    )
    positions_m = _satellite_positions(times_seconds, config)
    elevations_deg, visible = _visibility(
        positions_m,
        config.minimum_elevation_deg,
    )
    illuminated = _illumination(
        positions_m,
        times_seconds,
        config.solar_declination_deg,
    )
    active = illuminated & visible

    power_per_active_satellite_kw = (
        config.solar_irradiance_w_m2
        * config.mirror_area_m2
        * config.system_efficiency
        / 1_000.0
    )
    power_by_satellite_kw = active * power_per_active_satellite_kw

    interval_energy_kwh = np.zeros_like(power_by_satellite_kw)
    interval_duration_hours = np.diff(times_seconds) / 3_600.0
    interval_energy_kwh[1:] = (
        (power_by_satellite_kw[:-1] + power_by_satellite_kw[1:])
        * 0.5
        * interval_duration_hours[:, None]
    )
    cumulative_energy = np.cumsum(interval_energy_kwh, axis=0)

    return SimulationResult(
        times_seconds=times_seconds,
        positions_m=positions_m,
        elevations_deg=elevations_deg,
        illuminated=illuminated,
        visible=visible,
        power_by_satellite_kw=power_by_satellite_kw,
        energy_by_satellite_kwh=interval_energy_kwh,
        cumulative_energy_by_satellite_kwh=cumulative_energy,
    )
