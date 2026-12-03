# AmbuLink : prévision des missions d'ambulance par zone à Sfax

Prévision du nombre de missions d'ambulance de la semaine du **30 novembre au 6 décembre 2026** pour les six zones de Sfax, à partir de 13 semaines d'historique fictif (31 août au 29 novembre 2026).

## Résultat

| Zone | Missions prévues (30/11 – 06/12) | Part des missions | Erreur sur la semaine de test (MAE, missions/jour) |
|---|---:|---:|---:|
| Sfax Ville | 44 | 27,7 % | 2,75 |
| Sakiet Ezzit | 29 | 18,2 % | 2,29 |
| Sakiet Eddaier | 25 | 15,7 % | 0,57 |
| El Ain | 22 | 13,8 % | 0,74 |
| Route de Gremda | 21 | 13,2 % | 0,94 |
| Thyna | 18 | 11,3 % | 0,98 |
| **Total** | **159** | **100 %** | **1,38** |

![Missions par semaine et par zone : historique et prévision](prevision_par_zone.png)

**Lecture métier :** Sfax Ville concentre 28 % des missions prévues. C'est là qu'il faut positionner le plus d'ambulances, en priorité aux heures de pointe (8h-9h et 18h-19h).

## Démarche

**1. Données.** `data/missions.csv` simule la base d'AmbuLink : `mission_id`, `date`, `heure`, `zone`. Comme une vraie base de missions, elle ne contient pas les événements.

**2. Nettoyage.** La base contient 11 noms de zone au lieu de 6 : ils sont ramenés aux noms officiels (espaces en trop, majuscules, « Centre Ville » = Sfax Ville). Les doublons sont supprimés. Les 4 missions sans zone (moins de 1 %) sont retirées plutôt que remplacées, pour ne pas inventer de zone.

**3. Comptage.** Les missions sont comptées par jour et par zone (`nb_missions`), en mettant 0 les jours sans mission, puis résumées par semaine.

**4. Événements ajoutés automatiquement.** Le notebook construit une table d'événements séparée (date, événement, zone touchée) :

| Événement | Source | Zones touchées |
|---|---|---|
| Pluie (> 1 mm), forte chaleur (> 35 °C) | API Open-Meteo, météo réelle de Sfax | toutes |
| Jours fériés tunisiens | bibliothèque `holidays` | toutes |
| Rentrées universitaires et scolaire | liste de dates | toutes |
| Matchs au stade Taïeb Mhiri | liste de dates | Sfax Ville |

Cette table est transformée en une colonne 0/1 par événement avec `pd.crosstab`, puis jointe aux comptages par date (un match ne compte que pour Sfax Ville). Sur la période : 7 jours de pluie, 1 jour férié, 7 matchs, 3 rentrées et aucun jour de forte chaleur.

**5. Exploration.** Le volume moyen va de 2,7 missions par jour (Thyna) à 6,8 (Sfax Ville). Le dimanche est le jour le plus calme. Les jours de pluie comptent 42 % de missions en plus que la moyenne de la zone, et les jours de match 53 % de plus à Sfax Ville.

**6. Choix du modèle.** La variable à prédire compte des missions par jour : de petits entiers, jamais négatifs. C'est le cadre de la **régression de Poisson**, confirmé par un test de dispersion sur le modèle (rapport de 1,05, p = 0,225). Ses coefficients se lisent directement en effet multiplicatif :

| Variable | Effet sur le nombre de missions |
|---|---:|
| Pluie | × 1,45 |
| Match au stade | × 1,48 |
| Dimanche | × 0,83 |
| Sfax Ville (par rapport à El Ain) | × 2,05 |

Les variables sont sélectionnées par **backward elimination** : la tendance, les jours fériés, les rentrées et les jours autres que le dimanche ne sont pas significatifs (p > 0,05) et sont retirés.

**7. Évaluation.** Les modèles sont entraînés sur les 12 premières semaines et testés sur la semaine du 23 au 29 novembre, en respectant l'ordre du temps :

| Méthode | MAE (missions/jour) |
|---|---:|
| Baseline : moyenne du même jour de la semaine | 1,54 |
| Baseline : même jour de la semaine précédente | 1,81 |
| Régression linéaire | 1,37 |
| **Régression de Poisson** | **1,38** |

Les deux régressions battent les baselines, avec une précision équivalente. La régression de Poisson est retenue : elle est adaptée aux comptages et ne prédit jamais de valeur négative. Les événements améliorent la prévision : la MAE est de 1,48 sans eux et de 1,38 avec. Le jour du match du 29/11, le modèle prévoit 8,1 missions à Sfax Ville pour 9 réelles, contre 6,0 sans les événements.

**8. Prévision.** Le modèle est réentraîné sur les 13 semaines, puis il prédit chaque jour du 30/11 au 06/12 avec les événements connus pour cette semaine.

## Structure du dépôt

```
├── data/
│   ├── missions.csv          # base de missions fictive
│   └── meteo.csv             # météo de Sfax récupérée via Open-Meteo
├── generer_missions.py       # génération de data/missions.csv
├── prevision_missions.ipynb  # nettoyage, événements, exploration, modèles, prévision
├── prevision_par_zone.png    # graphique historique + prévision
└── requirements.txt
```

## Lancer le projet

```bash
pip install -r requirements.txt
jupyter notebook prevision_missions.ipynb
```

Technologies : Python, pandas, scikit-learn (`LinearRegression`, `PoissonRegressor`), statsmodels, matplotlib, API Open-Meteo.
