# Prédiction de l'étiquette DPE d'un logement

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-data-150458?logo=pandas&logoColor=white)
![scikit--learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![Statut](https://img.shields.io/badge/statut-collecte%20C1--C3-blue)

Projet chef-d'œuvre — formation en intelligence artificielle (Simplon, RNCP 37827).

Estimer l'étiquette énergie (DPE) d'un logement **avant tout diagnostic**, à partir de données publiques sur le logement, son bâtiment, sa commune et le climat local.

📄 [Slides de présentation (PDF)](docs/presentation-projet-dpe.pdf)

---

## Sommaire
- [Contexte](#contexte)
- [Architecture des données](#architecture-des-données)
- [Sources](#sources)
- [Premiers résultats](#premiers-résultats)
- [Structure du dépôt](#structure-du-dépôt)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Données personnelles et licences](#données-personnelles-et-licences)
- [Feuille de route](#feuille-de-route)

## Contexte

| | |
|---|---|
| **Problème** | Un propriétaire ou un acheteur ne connaît l'étiquette énergie d'un logement qu'après avoir payé un diagnostic, alors que les logements classés F et G sont progressivement interdits à la location (loi Climat et Résilience). |
| **Utilisateurs** | Propriétaires bailleurs, acheteurs, conseillers France Rénov' |
| **Tâche du modèle** | Classification de l'étiquette DPE (A-B, C, D, E, F, G) ; variante binaire « passoire thermique » (F/G) |
| **Périmètre** | Aisne (02) pour le prototype, France entière via le traitement big data |

## Architecture des données

```mermaid
flowchart LR
    A[API REST<br/>DPE ADEME, geo.api, Open-Meteo] --> N
    W[Page web<br/>Wikipédia - Scrapy] --> N
    F[Fichier<br/>INSEE RP Logement 2023] --> N
    B[(Base de données<br/>BDNB GeoPackage)] --> N
    S[Big data<br/>DPE France - PySpark] --> N
    N[Nettoyage et jointures<br/>pandas] --> P[(PostgreSQL)]
    P --> API[API de données<br/>FastAPI]
    API --> M[Modèle<br/>scikit-learn]
    M --> D[Application<br/>Django]
```

Les sources se relient par deux clés : le **code commune INSEE** et le **numéro de DPE**.

## Sources

| Type | Source | Licence | Format | Volume | Clé de jointure |
|---|---|---|---|---|---|
| API REST | [DPE logements existants — ADEME](https://data.ademe.fr) (`dpe03existant`) | Licence Ouverte 2.0 | JSON paginé | 102 812 DPE (Aisne) | `numero_dpe`, `code_insee_ban` |
| API REST | [geo.api.gouv.fr](https://geo.api.gouv.fr) · [Open-Meteo](https://open-meteo.com) (archive 2025) | Licence Ouverte 2.0 · CC BY 4.0 | JSON | 797 communes | code INSEE |
| Page web | [Wikipédia — communes de l'Aisne](https://fr.wikipedia.org/wiki/Liste_des_communes_de_l%27Aisne) | CC BY-SA 4.0 | HTML | ~800 communes | code INSEE |
| Fichier | [INSEE — RP Logement 2023](https://www.insee.fr), exploitation principale | Licence Ouverte 2.0 | CSV (format long) | 48 617 lignes → 797 communes | code INSEE |
| Base de données | [BDNB open — CSTB](https://bdnb.io), millésime 2026-02.b, dép. 02 | à confirmer | GeoPackage (SQLite), 1,6 Go | 130 992 DPE liés | `identifiant_dpe` |
| Big data | DPE logements existants — base France entière (ADEME) | Licence Ouverte 2.0 | Parquet | 16 187 729 lignes (échantillon : 198 313 × 219, 94 Mo) | `numero_dpe`, `code_insee_ban` |

**Taux de jointure :** 100 % (DPE × communes, météo, INSEE) · 81,7 % (DPE × BDNB ; 83 à 90 % de 2021 à 2025, 67 % en 2026 du fait du millésime BDNB).

## Premiers résultats

Modèle de référence : `HistGradientBoostingClassifier`, `class_weight="balanced"`, découpage stratifié 80/20.

| F1 macro | DPE + météo | + INSEE | + BDNB |
|---|---|---|---|
| Étiquette, 6 classes (aléatoire : 0,089) | 0,382 | 0,381 | **0,421** |
| Passoire F/G (aléatoire : 0,458) | 0,642 | 0,646 | **0,660** |

- Avec toutes les sources : **46,0 %** de bonnes étiquettes, **78,3 %** à une classe près, écart moyen 0,86 classe.
- Les variables au niveau du bâtiment (BDNB) apportent le gain ; les agrégats communaux (INSEE) n'en apportent pas.
- **Fuite de données exclue** : étiquette GES, consommations, et dans la BDNB les colonnes `dpe_mix_arrete_*`, `audit_energetique_*`, `rpls_*classe*`, `dpe_ter_*`.

## Structure du dépôt

```
projet-dpe/
├── data/
│   ├── raw/                      # données brutes (non versionnées)
│   └── processed/                # données transformées (non versionnées)
├── docs/
│   └── presentation-projet-dpe.pdf  # slides de présentation
├── notebooks/
│   └── 01_exploration.ipynb      # exploration, jointures, modèle de référence
├── sql/
│   └── extract_bdnb.sql          # extraction BDNB : jointures + GROUP BY
├── src/
│   ├── api_dpe.py                # API ADEME, pagination
│   ├── api_communes_meteo.py     # geo.api.gouv.fr + Open-Meteo
│   ├── fichier_insee.py          # INSEE format long → une ligne par commune
│   ├── bdd_bdnb.py               # requête SQL sur le GeoPackage BDNB
│   ├── check_robots.py           # vérification robots.txt avant scraping
│   ├── bigdata_echantillon_api.py# échantillon big data (1 mois, France)
│   └── bigdata_sample.py         # échantillon depuis un export CSV complet
├── .env.example
├── requirements.txt
└── README.md
```

## Installation

```bash
git clone https://github.com/guerguet-matisse/projet-dpe.git
cd projet-dpe
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env              # puis renseigner SCRAPER_CONTACT
```

## Utilisation

| Étape | Commande | Sortie |
|---|---|---|
| 1. API DPE | `python src/api_dpe.py --dep 02` | `data/raw/dpe_api_02.jsonl` |
| 2. Communes et météo | `python src/api_communes_meteo.py --dep 02 --year 2025` | `data/raw/communes_02.json`, `meteo_02_2025.csv` |
| 3. Fichier INSEE | `python src/fichier_insee.py data/raw/DS_RP_LOGEMENT_PRINC_2023_data.csv --dep 02` | `data/processed/insee_logement_02.csv` |
| 4. Base BDNB | `python src/bdd_bdnb.py data/raw/gpkg/bdnb.gpkg` | `data/processed/bdnb_dpe_02.csv` |
| 5. Scraping (contrôle) | `python src/check_robots.py` | statut robots.txt par page |
| 6. Big data | `python src/bigdata_echantillon_api.py --debut 2026-11-01 --fin 2026-11-30` | `data/raw/dpe_bigdata_echantillon_2026-11.parquet` |
| 7. Exploration | `notebooks/01_exploration.ipynb` | statistiques, jointures, scores |

Les fichiers INSEE et BDNB se téléchargent manuellement (liens dans [Sources](#sources)).

## Données personnelles et licences

- **RGPD** : aucune adresse ni aucun numéro de DPE affichés dans l'application ; seule la commune est conservée ; aucune tentative de réidentification ; la table `proprietaire` de la BDNB n'est pas exploitée.
- **Scraping** : `robots.txt` vérifié (HTTP 200, pages autorisées), robot identifié, une requête par seconde.
- **Attribution** : ADEME, INSEE, IGN/CSTB (BDNB), Etalab (geo.api.gouv.fr) — Licence Ouverte 2.0 ; *Weather data by [Open-Meteo.com](https://open-meteo.com)* (CC BY 4.0) ; Wikipédia (CC BY-SA 4.0, table dérivée publiée sous la même licence).
- **Secrets** : aucune clé dans le code ; variables d'environnement dans `.env` (non versionné).

## Feuille de route

| Compétences | Étape | Contenu | Période |
|---|---|---|---|
| C1 – C3 | Collecte | 5 sources, nettoyage, jointures | déc. 2026 – fév. 2027 |
| C4 – C5 | Stockage et API | modèle Merise, PostgreSQL, FastAPI + OAuth2 | février 2027 |
| C6 – C8 | Service d'IA | intégration d'un LLM (explication de l'étiquette, travaux prioritaires) | février 2027 |
| C9 – C13 | Modèle | entraînement France entière (PySpark), suivi, API de prédiction | mars 2027 |
| C14 – C19 | Application | application Django | mars – avril 2027 |

Les codes C1 à C19 sont les compétences du référentiel RNCP 37827 évaluées par le jury.

**Points à valider avec le formateur :** choix de la cible (6 classes ou binaire), recevabilité de l'API et du big data issus du même producteur, licence de la BDNB open, accès à la base DPE complète depuis Colab.

---

**Auteur** : Matisse Guerguet — [github.com/guerguet-matisse](https://github.com/guerguet-matisse)
