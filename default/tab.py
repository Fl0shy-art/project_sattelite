import matplotlib.pyplot as plt
import numpy as np

# ==========================================
# PARAMETRES DE LA SIMULATION 3D (LUNE + 8 SATELITES MLO POLAIRES)
# ==========================================

n = 9  # Corps 0 = Lune, Corps 1 à 8 = Satellites MLO (Total 9 corps)
G_si = 6.67430e-11  # Constante gravitationnelle (SI)

M_lune = 7.342e22  # Masse de la Lune (kg)
M_sat = 2000.0  # Masse d'un satellite (kg)
M = [M_lune] + [M_sat] * 8

h = 15.0  # Pas de temps en secondes
t_max = 10800  # Durée de simulation (3 heures = ~1 orbite complète MLO)
t = np.arange(0, t_max, h)

Y = np.zeros((6 * n, len(t)))

# Dimensions lunaires et orbitales (en mètres)
R_lune = 1.7374e6  # Rayon de la Lune
r_orbit = R_lune + 1.0e6  # Altitude 1000 km -> Rayon orbital 2737.4 km
v_orbit = np.sqrt((G_si * M_lune) / r_orbit)  # Vitesse orbitale (~1633 m/s)

# --- CONDITIONS INITIALES 3D (8 Satellites sur 2 plans orbitaux de 4) ---
# Corps 0 : La Lune au centre (0, 0, 0)
Y[0, 0], Y[1, 0], Y[2, 0] = 0.0, 0.0, 0.0

# Répartition des 8 satellites :
# Plan 1 (RAAN = 0°) : 4 satellites espacés de 90° (u = 0°, 90°, 180°, 270°)
# Plan 2 (RAAN = 90°) : 4 satellites décalés (u = 45°, 135°, 225°, 315°)
sat_configs = [
    (0.0, 0.0),  # Sat 1: Plan 1, 0°
    (0.0, np.pi / 2),  # Sat 2: Plan 1, 90°
    (0.0, np.pi),  # Sat 3: Plan 1, 180°
    (0.0, 3 * np.pi / 2),  # Sat 4: Plan 1, 270°
    (np.pi / 2, np.pi / 4),  # Sat 5: Plan 2 (RAAN 90°), 45°
    (np.pi / 2, 3 * np.pi / 4),  # Sat 6: Plan 2 (RAAN 90°), 135°
    (np.pi / 2, 5 * np.pi / 4),  # Sat 7: Plan 2 (RAAN 90°), 225°
    (np.pi / 2, 7 * np.pi / 4),  # Sat 8: Plan 2 (RAAN 90°), 315°
]

for i, (raan, u) in enumerate(sat_configs, start=1):
  # Position dans le plan orbital
  x_orb = r_orbit * np.cos(u)
  z_orb = r_orbit * np.sin(u)
  y_orb = 0.0

  # Rotation selon le RAAN autour de l'axe Z
  x = x_orb * np.cos(raan) - y_orb * np.sin(raan)
  y = x_orb * np.sin(raan) + y_orb * np.cos(raan)
  z = z_orb

  Y[i, 0] = x
  Y[i + n, 0] = y
  Y[i + 2 * n, 0] = z

  # Vitesses correspondantes
  vx_orb = -v_orbit * np.sin(u)
  vz_orb = v_orbit * np.cos(u)
  vy_orb = 0.0

  vx = vx_orb * np.cos(raan) - vy_orb * np.sin(raan)
  vy = vx_orb * np.sin(raan) + vy_orb * np.cos(raan)
  vz = vz_orb

  Y[i + 3 * n, 0] = vx
  Y[i + 4 * n, 0] = vy
  Y[i + 5 * n, 0] = vz


# ==========================================
# MODELE PHYSIQUE (GRAVITATION N-CORPS 3D)
# ==========================================
def F(t, X, M_list):
  dX = np.zeros(6 * n)
  dX[: (3 * n)] = X[(3 * n) :]  # Vitesse

  for i in range(n):
    for j in range(n):
      if i != j:
        dx = X[i] - X[j]
        dy = X[i + n] - X[j + n]
        dz = X[i + 2 * n] - X[j + 2 * n]

        dist3 = (dx**2 + dy**2 + dz**2) ** (3 / 2)
        if dist3 == 0:
          continue

        dX[i + 3 * n] += -G_si * M_list[j] * dx / dist3
        dX[i + n + 3 * n] += -G_si * M_list[j] * dy / dist3
        dX[i + 2 * n + 3 * n] += -G_si * M_list[j] * dz / dist3
  return dX


# ==========================================
# RESOLUTION NUMERIQUE (RUNGE-KUTTA 2)
# ==========================================
for i in range(1, len(t)):
  A = F(t[i - 1], Y[:, i - 1], M)
  B = F(t[i], Y[:, i - 1] + h * A, M)
  Y[:, i] = Y[:, i - 1] + h * (A + B) / 2


# ==========================================
# VISUALISATION 3D
# ==========================================
fig = plt.figure(figsize=(10, 9))
ax = fig.add_subplot(projection="3d")

# Dessin de la sphère de la Lune en 3D
u_sphere = np.linspace(0, 2 * np.pi, 30)
v_sphere = np.linspace(0, np.pi, 30)
x_moon = (R_lune / 1e3) * np.outer(np.cos(u_sphere), np.sin(v_sphere))
y_moon = (R_lune / 1e3) * np.outer(np.sin(u_sphere), np.sin(v_sphere))
z_moon = (R_lune / 1e3) * np.outer(np.ones(np.size(u_sphere)), np.cos(v_sphere))

ax.plot_surface(
    x_moon,
    y_moon,
    z_moon,
    color="lightgray",
    alpha=0.5,
    edgecolor="none",
    label="Lune",
)

# Repérage du Pôle Sud (Base Shackleton)
ax.scatter(
    [0],
    [0],
    [-R_lune / 1e3],
    color="black",
    s=80,
    marker="*",
    label="Pôle Sud (Base Shackleton)",
)

# Tracé des trajectoires 3D des 8 satellites miroirs
couleurs = [
    "blue",
    "green",
    "red",
    "cyan",
    "magenta",
    "orange",
    "purple",
    "brown",
]
for i in range(1, 9):
  x_km = Y[i, :] / 1e3
  y_km = Y[i + n, :] / 1e3
  z_km = Y[i + 2 * n, :] / 1e3

  ax.plot(
      x_km,
      y_km,
      z_km,
      color=couleurs[i - 1],
      linestyle="--",
      linewidth=1.5,
      label=f"Satellite MLO {i}",
  )
  ax.scatter(x_km[-1], y_km[-1], z_km[-1], color=couleurs[i - 1], s=40)

ax.set_title(
    "Constellation 3D de 8 Satellites Miroirs en Orbite MLO Polaire",
    fontsize=12,
    pad=15,
)
ax.set_xlabel("X (km)")
ax.set_ylabel("Y (km)")
ax.set_zlabel("Z (km)")

max_range = (r_orbit / 1e3) * 1.2
ax.set_xlim([-max_range, max_range])
ax.set_ylim([-max_range, max_range])
ax.set_zlim([-max_range, max_range])

ax.legend(loc="upper left", fontsize=7)
plt.show()