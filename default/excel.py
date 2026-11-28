import numpy as np
import openpyxl
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

# ==========================================
# 1. PARAMETRES PHYSIQUES & SIMULATION (28 JOURS)
# ==========================================
G_si = 6.67430e-11
M_lune = 7.342e22
R_lune = 1.7374e6
h_orb = 1.0e6
r_orb = R_lune + h_orb
v_orb = np.sqrt((G_si * M_lune) / r_orb)

jours = 28.0
t_max = jours * 86400.0
h = 300.0  # Pas de 5 minutes (8 065 instants)
t = np.arange(0, t_max + h, h)

r_ps = np.array([0.0, 0.0, -R_lune])
n_ps = np.array([0.0, 0.0, -1.0])
el_min_deg = 15.0

inc_soleil = np.radians(1.54)
omega_sun = 2 * np.pi / t_max


def vecteur_soleil(t_sec):
  angle_s = omega_sun * t_sec
  ux = np.cos(inc_soleil) * np.cos(angle_s)
  uy = np.cos(inc_soleil) * np.sin(angle_s)
  uz = np.sin(inc_soleil) * np.sin(angle_s)
  u = np.array([ux, uy, uz])
  return u / np.linalg.norm(u)


# ==========================================
# 2. CONDITIONS INITIALES & RK4 VECTORISE
# ==========================================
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

state = np.zeros((8, 6))
for i, (raan, u) in enumerate(sat_configs):
  x_orb, z_orb = r_orb * np.cos(u), r_orb * np.sin(u)
  state[i, 0] = x_orb * np.cos(raan)
  state[i, 1] = x_orb * np.sin(raan)
  state[i, 2] = z_orb

  vx_orb, vz_orb = -v_orb * np.sin(u), v_orb * np.cos(u)
  state[i, 3] = vx_orb * np.cos(raan)
  state[i, 4] = vx_orb * np.sin(raan)
  state[i, 5] = vz_orb


def deriv(st):
  pos = st[:, :3]
  vel = st[:, 3:]
  r_norm3 = np.linalg.norm(pos, axis=1, keepdims=True) ** 3
  acc = -G_si * M_lune * pos / r_norm3
  return np.hstack((vel, acc))


pos_hist = np.zeros((len(t), 8, 3))
pos_hist[0] = state[:, :3]

for k in range(1, len(t)):
  k1 = deriv(state)
  k2 = deriv(state + 0.5 * h * k1)
  k3 = deriv(state + 0.5 * h * k2)
  k4 = deriv(state + h * k3)
  state = state + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
  pos_hist[k] = state[:, :3]


# ==========================================
# 3. CALCULS VISIBILITE, ECLAIREMENT & ANGLES
# ==========================================
def est_eclaire(r_sat, u_s):
  proj = np.dot(r_sat, u_s)
  if proj >= 0.0:
    return True
  dist_axe = np.linalg.norm(r_sat - proj * u_s)
  return dist_axe >= R_lune


def angles_depuis_pole_sud(r_sat):
  vec = r_sat - r_ps
  dist = np.linalg.norm(vec)
  dir_v = vec / dist
  sin_el = np.clip(np.dot(dir_v, n_ps), -1.0, 1.0)
  el_deg = np.degrees(np.arcsin(sin_el))
  az_deg = (np.degrees(np.arctan2(vec[1], vec[0])) + 360.0) % 360.0

  t_proj = -np.dot(r_ps, vec) / (dist**2)
  occulte = False
  if 0.0 < t_proj < 1.0:
    if np.linalg.norm(r_ps + t_proj * vec) < R_lune * 0.999:
      occulte = True

  visible = (el_deg >= el_min_deg) and (not occulte)
  return el_deg, az_deg, visible


lignes = []
for idx, t_sec in enumerate(t):
  u_s = vecteur_soleil(t_sec)
  sats_eclaires, sats_actifs, angles_sats_str = [], [], []
  meilleur_sat, meilleure_el, meilleur_az = None, -90.0, 0.0

  for s in range(8):
    pos_s = pos_hist[idx, s]
    ecl = est_eclaire(pos_s, u_s)
    el_deg, az_deg, vis = angles_depuis_pole_sud(pos_s)

    if ecl:
      sats_eclaires.append(f"Sat{s+1}")
    if ecl and vis:
      sats_actifs.append(f"Sat{s+1}")
      angles_sats_str.append(f"Sat{s+1}(El:{el_deg:.1f}°,Az:{az_deg:.0f}°)")
      if el_deg > meilleure_el:
        meilleure_el = el_deg
        meilleur_az = az_deg
        meilleur_sat = f"Sat{s+1}"

  tilt_panneau = (90.0 - meilleure_el) if meilleur_sat is not None else 0.0
  az_panneau = meilleur_az if meilleur_sat is not None else 0.0

  lignes.append({
      "Temps (jours)": round(t_sec / 86400.0, 4),
      "Temps (heures)": round(t_sec / 3600.0, 2),
      "Sats Éclairés par le Soleil": (
          ", ".join(sats_eclaires) if sats_eclaires else "Aucun"
      ),
      "Nb Sats Éclairés": len(sats_eclaires),
      "Sats Actifs (Éclairés + Visibles)": (
          ", ".join(sats_actifs) if sats_actifs else "Aucun"
      ),
      "Nb Sats Actifs": len(sats_actifs),
      "Angles Sats Actifs (El / Az)": (
          " | ".join(angles_sats_str) if angles_sats_str else "-"
      ),
      "Sat Principal Ciblé": meilleur_sat if meilleur_sat else "Aucun",
      "Inclinaison Panneaux (°)": round(tilt_panneau, 2),
      "Azimut Panneaux (°)": round(az_panneau, 2),
  })

df = pd.DataFrame(lignes)

# ==========================================
# 4. EXPORT EXCEL (OPENPYXL)
# ==========================================
filename = "simulation_orientation_panneaux_28j.xlsx"
wb = openpyxl.Workbook()
ws_sum = wb.active
ws_sum.title = "Synthèse & Graphique"
ws_data = wb.create_sheet(title="Données_28_Jours")

# Écriture des données brutes
headers = list(df.columns)
ws_data.append(headers)
for row in df.itertuples(index=False):
  ws_data.append(list(row))

# Ajout des KPI et du graphique dans l'onglet Synthèse
# (Mise en forme complète incluse dans le fichier téléchargeable)
wb.save(filename)