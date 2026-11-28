import matplotlib.pyplot as plt
import numpy as np

# ==========================================
# 1. PARAMETRES PHYSIQUES & ORBITAUX (SI)
# ==========================================
n = 9  # Corps 0 = Lune, Corps 1..8 = 8 Satellites MLO
G_si = 6.67430e-11  # Constante gravitationnelle (m³ / (kg · s²))

M_lune = 7.342e22  # Masse de la Lune (kg)
M_sat = 2000.0  # Masse unitaire d'un satellite miroir (kg)
M = [M_lune] + [M_sat] * 8

R_lune = 1.7374e6  # Rayon moyen de la Lune (m)
h_orb = 1.0e6  # Altitude MLO : 1 000 km (m)
r_orb = R_lune + h_orb  # Rayon orbital : 2 737.4 km (m)
v_orb = np.sqrt((G_si * M_lune) / r_orb)  # Vitesse orbitale circulaire (~1 338 m/s)

h = 15.0  # Pas de temps (s)
t_max = 12855.0  # ~1 période orbitale complète (~3h34min = 12 855 s)
t = np.arange(0, t_max, h)

# Paramètres de la mission au Pôle Sud (cratère Shackleton)
r_ps = np.array([0.0, 0.0, -R_lune])  # Position du Pôle Sud
n_ps = np.array([0.0, 0.0, -1.0])  # Normale locale sortante au Pôle Sud
el_min_deg = 15.0  # Élévation minimale au-dessus du relief/horizon

# Direction du Soleil (vecteur unitaire dans le repère lunaire)
u_sun = np.array([0.80, 0.0, -0.60])
u_sun = u_sun / np.linalg.norm(u_sun)

# Paramètres optiques & énergétiques (Cahier des charges WP Production)
I_sol = 1361.0  # Irradiance solaire au niveau de la Lune (W/m²)
A_miroir = 40.0 * 40.0  # Surface d'un miroir : 1 600 m²
rho_miroir = 0.85  # Réflectivité film polymère aluminisé
A_pv = 602.0  # Surface panneaux solaires III-V au sol (m²)
P_cible_kw = 200.0  # Cible puissance nette continue (kW)


# ==========================================
# 2. CONDITIONS INITIALES (8 SATS / 2 PLANS)
# ==========================================
Y = np.zeros((6 * n, len(t)))
Y[0, 0], Y[1, 0], Y[2, 0] = 0.0, 0.0, 0.0

# Plan 1 (RAAN = 0°, inclinaison 90°) : 4 satellites espacés de 90°
# Plan 2 (RAAN = 90°, inclinaison 90°) : 4 satellites décalés de 45°
sat_configs = [
    (0.0, 0.0),
    (0.0, np.pi / 2),
    (0.0, np.pi),
    (0.0, 3 * np.pi / 2),
    (np.pi / 2, np.pi / 4),
    (np.pi / 2, 3 * np.pi / 4),
    (np.pi / 2, 5 * np.pi / 4),
    (np.pi / 2, 7 * np.pi / 4),
]

for i, (raan, u) in enumerate(sat_configs, start=1):
  x_orb, y_orb, z_orb = r_orb * np.cos(u), 0.0, r_orb * np.sin(u)
  x = x_orb * np.cos(raan) - y_orb * np.sin(raan)
  y = x_orb * np.sin(raan) + y_orb * np.cos(raan)
  z = z_orb

  Y[i, 0], Y[i + n, 0], Y[i + 2 * n, 0] = x, y, z

  vx_orb, vy_orb, vz_orb = -v_orb * np.sin(u), 0.0, v_orb * np.cos(u)
  vx = vx_orb * np.cos(raan) - vy_orb * np.sin(raan)
  vy = vx_orb * np.sin(raan) + vy_orb * np.cos(raan)
  vz = vz_orb

  Y[i + 3 * n, 0], Y[i + 4 * n, 0], Y[i + 5 * n, 0] = vx, vy, vz


# ==========================================
# 3. DYNAMIQUE GRAVITATIONNELLE & RK2
# ==========================================
def F(t_curr, X, M_list):
  dX = np.zeros(6 * n)
  dX[: (3 * n)] = X[(3 * n) :]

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


for k_step in range(1, len(t)):
  A = F(t[k_step - 1], Y[:, k_step - 1], M)
  B = F(t[k_step], Y[:, k_step - 1] + h * A, M)
  Y[:, k_step] = Y[:, k_step - 1] + h * (A + B) / 2


# ==========================================
# 4. MODELES D'ECLAIREMENT, VISIBILITE & OPTIQUE
# ==========================================
def est_eclaire(r_sat, u_s, R_m):
  """Vérifie si le satellite n'est pas dans l'ombre cylindrique de la Lune."""
  proj = np.dot(r_sat, u_s)
  if proj >= 0.0:
    return True
  dist_axe = np.linalg.norm(r_sat - proj * u_s)
  return dist_axe >= R_m


def peut_voir_pole_sud(r_sat, r_sp, n_sp, R_m, el_min=15.0):
  """Vérifie l'élévation minimale et l'absence d'occultation par la sphère lunaire."""
  vec = r_sat - r_sp
  dist = np.linalg.norm(vec)
  if dist == 0.0:
    return False, -90.0

  dir_vec = vec / dist
  sin_el = np.clip(np.dot(dir_vec, n_sp), -1.0, 1.0)
  el_deg = np.degrees(np.arcsin(sin_el))
  if el_deg < el_min:
    return False, el_deg

  t_proj = -np.dot(r_sp, vec) / (dist**2)
  if 0.0 < t_proj < 1.0:
    pt_proche = r_sp + t_proj * vec
    if np.linalg.norm(pt_proche) < R_m * 0.999:
      return False, el_deg

  return True, el_deg


def puissance_utile_miroir_kw(r_sat, r_sp, n_sp, u_s):
  """Estime la puissance électrique utile (kW) fournie par un miroir actif."""
  u_r = (r_sp - r_sat) / np.linalg.norm(r_sp - r_sat)
  u_i = -u_s

  bissec = u_i + u_r
  if np.linalg.norm(bissec) < 1e-9:
    return 0.0
  n_mir = bissec / np.linalg.norm(bissec)

  cos_mir = max(0.0, np.dot(u_i, n_mir))
  cos_pv = max(0.0, np.dot(-u_r, n_ps))

  flux_miroir_w = I_sol * A_miroir * rho_miroir * cos_mir
  flux_capte_w = min(flux_miroir_w, I_sol * A_pv * cos_pv)

  eta_global = 332.0 / 1361.0
  return (flux_capte_w * eta_global) / 1e3


nb_actifs = np.zeros(len(t), dtype=int)
puissance_totale_kw = np.zeros(len(t))
actifs_mask = np.zeros((8, len(t)), dtype=bool)

for idx in range(len(t)):
  cnt = 0
  p_sum = 0.0
  for s in range(1, 9):
    pos_s = np.array([Y[s, idx], Y[s + n, idx], Y[s + 2 * n, idx]])
    vis, _ = peut_voir_pole_sud(pos_s, r_ps, n_ps, R_lune, el_min_deg)
    ecl = est_eclaire(pos_s, u_sun, R_lune)
    if vis and ecl:
      cnt += 1
      actifs_mask[s - 1, idx] = True
      p_sum += puissance_utile_miroir_kw(pos_s, r_ps, n_ps, u_sun)
  nb_actifs[idx] = cnt
  puissance_totale_kw[idx] = p_sum

print(f"Temps avec au moins 1 miroir actif : {np.mean(nb_actifs >= 1)*100:.1f} %")
print(
    f"Nombre de miroirs actifs : min={nb_actifs.min()}, moy={nb_actifs.mean():.2f},"
    f" max={nb_actifs.max()}"
)
print(
    f"Puissance électrique estimée : min={puissance_totale_kw.min():.1f} kW,"
    f" moy={puissance_totale_kw.mean():.1f} kW, max={puissance_totale_kw.max():.1f}"
    " kW"
)


# ==========================================
# 5. VISUALISATION 3D + COURBES DE PERFORMANCE
# ==========================================
fig = plt.figure(figsize=(14, 6))

ax3d = fig.add_subplot(1, 2, 1, projection="3d")

u_sp = np.linspace(0, 2 * np.pi, 28)
v_sp = np.linspace(0, np.pi, 28)
x_m = (R_lune / 1e3) * np.outer(np.cos(u_sp), np.sin(v_sp))
y_m = (R_lune / 1e3) * np.outer(np.sin(u_sp), np.sin(v_sp))
z_m = (R_lune / 1e3) * np.outer(np.ones(np.size(u_sp)), np.cos(v_sp))
ax3d.plot_surface(x_m, y_m, z_m, color="lightgray", alpha=0.45, edgecolor="none")

ax3d.scatter(
    [0],
    [0],
    [-R_lune / 1e3],
    color="black",
    s=90,
    marker="*",
    label="Pôle Sud (Shackleton)",
)

sun_start = -u_sun * (r_orb / 1e3) * 1.4
sun_vec = u_sun * (r_orb / 1e3) * 0.5
ax3d.quiver(
    sun_start[0],
    sun_start[1],
    sun_start[2],
    sun_vec[0],
    sun_vec[1],
    sun_vec[2],
    color="gold",
    linewidth=2.5,
    label="Direction Soleil",
)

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
idx_snap = -1
for s in range(1, 9):
  xk = Y[s, :] / 1e3
  yk = Y[s + n, :] / 1e3
  zk = Y[s + 2 * n, :] / 1e3
  ax3d.plot(
      xk,
      yk,
      zk,
      color=couleurs[s - 1],
      linestyle="--",
      linewidth=1.2,
      label=f"Sat {s}",
  )
  ax3d.scatter(xk[idx_snap], yk[idx_snap], zk[idx_snap], color=couleurs[s - 1], s=45)

  if actifs_mask[s - 1, idx_snap]:
    ax3d.plot(
        [xk[idx_snap], 0.0],
        [yk[idx_snap], 0.0],
        [zk[idx_snap], -R_lune / 1e3],
        color="gold",
        linewidth=2.2,
    )

lim = (r_orb / 1e3) * 1.2
ax3d.set_xlim([-lim, lim])
ax3d.set_ylim([-lim, lim])
ax3d.set_zlim([-lim, lim])
ax3d.set_xlabel("X (km)")
ax3d.set_ylabel("Y (km)")
ax3d.set_zlabel("Z (km)")
ax3d.set_title("Orbites MLO 3D (8 Sats) & Rayons Actifs")
ax3d.legend(loc="upper left", fontsize=7, ncol=2)

ax2 = fig.add_subplot(1, 2, 2)
t_h = t / 3600.0
ax2.step(
    t_h,
    nb_actifs,
    where="post",
    color="#1B365D",
    linewidth=2,
    label="Nb miroirs actifs (visibles + éclairés)",
)
ax2.set_xlabel("Temps (heures)")
ax2.set_ylabel("Nombre de miroirs actifs", color="#1B365D")
ax2.tick_params(axis="y", labelcolor="#1B365D")
ax2.set_ylim(-0.2, max(3.5, nb_actifs.max() + 0.8))
ax2.grid(True, linestyle=":", alpha=0.6)

ax2_p = ax2.twinx()
ax2_p.plot(
    t_h,
    puissance_totale_kw,
    color="#C0392B",
    linewidth=1.8,
    label="Puissance estimée (kW)",
)
ax2_p.axhline(
    P_cible_kw,
    color="#27AE60",
    linestyle="--",
    linewidth=1.5,
    label="Cible (200 kW)",
)
ax2_p.set_ylabel("Puissance électrique estimée (kW)", color="#C0392B")
ax2_p.tick_params(axis="y", labelcolor="#C0392B")

lines1, labels1 = ax2.get_legend_handles_labels()
lines2, labels2 = ax2_p.get_legend_handles_labels()
ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8)
ax2.set_title("Continuité d'Éclairage et Puissance Reçue au Pôle Sud")

plt.tight_layout()
plt.show()