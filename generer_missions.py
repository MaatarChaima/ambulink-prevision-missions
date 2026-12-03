"""
Génère data/missions.csv : 13 semaines de missions FICTIVES d'ambulance à Sfax
(du lundi 31/08/2026 au dimanche 29/11/2026).

Le fichier simule la base d'AmbuLink : mission_id, date, heure, zone.
Il ne contient AUCUNE colonne d'événement (comme une vraie base de missions).

Pour que les données soient réalistes, le nombre de missions est influencé par
de VRAIS événements de Sfax, récupérés automatiquement :
- météo (pluie, forte chaleur) : API Open-Meteo (gratuite, sans clé) ;
- jours fériés tunisiens : bibliothèque `holidays` ;
- matchs au stade Taïeb Mhiri et rentrées : petites listes de dates.

Installation : pip install pandas numpy requests holidays
"""

import holidays
import numpy as np
import pandas as pd
import requests

SEED = 42
DEBUT, FIN = "2026-08-31", "2026-11-29"     # 91 jours = 13 semaines complètes
SFAX_LAT, SFAX_LON = 34.74, 10.76

# Nombre moyen de missions par jour et par zone
ZONES = {"Sfax Ville": 6.0, "Sakiet Ezzit": 4.0, "Sakiet Eddaier": 3.5,
         "El Ain": 3.0, "Route de Gremda": 3.0, "Thyna": 2.5}

# Effet du jour de la semaine (0 = lundi ... 6 = dimanche)
EFFET_JOUR = [1.10, 1.00, 1.00, 1.00, 1.05, 0.95, 0.85]

# Répartition des missions dans la journée (0h -> 23h)
POIDS_HEURE = np.array([1, 1, 1, 1, 1, 2, 3, 5, 7, 7, 6, 5,
                        5, 5, 4, 4, 5, 6, 7, 7, 6, 4, 3, 2], dtype=float)
POIDS_HEURE /= POIDS_HEURE.sum()

# Matchs au stade Taïeb Mhiri (zone Sfax Ville) : CSS (Ligue 1, Coupe de la CAF)
# et équipe nationale (Tunisie - Libye, 13/11)
MATCHS_STADE = ["2026-09-13", "2026-09-20", "2026-10-24", "2026-10-29",
                "2026-11-13", "2026-11-21", "2026-11-29"]
# Rentrées : universités (01/09 et 12/09) et élèves du primaire/secondaire (15/09)
RENTREE = ["2026-09-01", "2026-09-12", "2026-09-15"]

# Effet des événements sur le nombre de missions
EFFET_PLUIE, EFFET_CHALEUR, EFFET_FERIE = 1.30, 1.15, 0.90
EFFET_MATCH_SFAX_VILLE, EFFET_RENTREE = 1.40, 1.20

# --- 1. Récupération automatique de la météo réelle de Sfax -----------------
url = ("https://api.open-meteo.com/v1/forecast"
       f"?latitude={SFAX_LAT}&longitude={SFAX_LON}"
       "&daily=precipitation_sum,temperature_2m_max"
       "&timezone=Africa/Tunis&past_days=92&forecast_days=1")
meteo = pd.DataFrame(requests.get(url, timeout=30).json()["daily"])
meteo["time"] = pd.to_datetime(meteo["time"])
meteo = meteo.set_index("time")
jours_pluie = set(meteo.index[meteo["precipitation_sum"] > 1])
jours_chaleur = set(meteo.index[meteo["temperature_2m_max"] > 35])

# --- 2. Jours fériés tunisiens ------------------------------------------------
jours_feries = {pd.Timestamp(d) for d in holidays.TN(years=2026)}

# --- 3. Génération des missions ------------------------------------------------
rng = np.random.default_rng(SEED)
jours = pd.date_range(DEBUT, FIN, freq="D")
missions = []
for i, jour in enumerate(jours):
    tendance = 1 + 0.10 * i / (len(jours) - 1)          # +10 % sur la période
    facteur = EFFET_JOUR[jour.day_of_week] * tendance
    if jour in jours_pluie:
        facteur *= EFFET_PLUIE
    if jour in jours_chaleur:
        facteur *= EFFET_CHALEUR
    if jour in jours_feries:
        facteur *= EFFET_FERIE
    if jour.strftime("%Y-%m-%d") in RENTREE:
        facteur *= EFFET_RENTREE
    for zone, moyenne in ZONES.items():
        lam = moyenne * facteur
        if zone == "Sfax Ville" and jour.strftime("%Y-%m-%d") in MATCHS_STADE:
            lam *= EFFET_MATCH_SFAX_VILLE
        nb = rng.poisson(lam)
        heures = rng.choice(24, size=nb, p=POIDS_HEURE)
        minutes = rng.integers(0, 60, size=nb)
        for h, m in zip(heures, minutes):
            missions.append({"date": jour.strftime("%Y-%m-%d"),
                             "heure": f"{h:02d}:{m:02d}", "zone": zone})

df = pd.DataFrame(missions).sort_values(["date", "heure"]).reset_index(drop=True)
df.insert(0, "mission_id", [f"M{i + 1:05d}" for i in range(len(df))])

# --- 4. Quelques défauts réalistes (environ 1 à 2 % des lignes) --------------
idx = rng.choice(len(df), size=12, replace=False)
df.loc[idx[:6], "zone"] = ["Centre Ville", "sfax ville", "Sfax-Ville",
                           "Sakiet Ezzit ", "sakiet eddaier", "Centre Ville"]
df.loc[idx[6:10], "zone"] = None                      # zones manquantes
df = pd.concat([df, df.loc[idx[10:]]])                # 2 missions en double
df = df.sort_values(["date", "heure"]).reset_index(drop=True)

df.to_csv("data/missions.csv", index=False)
print(f"{len(df)} lignes enregistrées dans data/missions.csv")
print(f"Jours de pluie : {len(jours_pluie & set(jours))}, "
      f"de forte chaleur : {len(jours_chaleur & set(jours))}, "
      f"fériés : {len(jours_feries & set(jours))}")
