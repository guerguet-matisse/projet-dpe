# Projet chef-d'œuvre — Prédire l'étiquette DPE d'un logement

## Sujet (2 phrases)
**Problème :** un propriétaire ou un acheteur ne sait pas quelle étiquette énergie aura un logement avant de payer un diagnostic, ni si c'est une « passoire thermique » (F/G) interdite à la location.
**Tâche du modèle :** classer un logement dans une étiquette DPE (A à G) à partir de ses caractéristiques (période de construction, surface, type, énergie de chauffage, matériaux du bâtiment), de sa commune et du climat local.

- Utilisateurs : propriétaire bailleur, acheteur, conseiller France Rénov'
- Variable à prédire : `etiquette_dpe` (classification ; A et B regroupées) — variante binaire : passoire F/G oui/non
- Périmètre : Aisne (02) pour la collecte et le prototype, France entière via le big data
- Clés de jointure : **code commune INSEE** (communes, météo, INSEE) et **numéro de DPE** (BDNB)

## Tableau des sources

| Type | Source | Lien | Licence | Format | Volume | Clé de jointure |
|---|---|---|---|---|---|---|
| API REST | DPE logements existants (ADEME) | data.ademe.fr — jeu `dpe03existant` (API data-fair, sans clé) | Licence Ouverte 2.0 | JSON paginé | 102 812 DPE (Aisne) | `numero_dpe`, `code_insee_ban` |
| API REST (complément) | geo.api.gouv.fr + Open-Meteo (archive) | geo.api.gouv.fr · archive-api.open-meteo.com | Licence Ouverte 2.0 · CC BY 4.0 | JSON | 797 communes, météo 2025 | `code` INSEE |
| Page web | Wikipédia : liste des communes de l'Aisne + fiches communes | fr.wikipedia.org/wiki/Liste_des_communes_de_l'Aisne | CC BY-SA 4.0 | HTML | ~800 communes | code INSEE |
| Fichier | INSEE — RP Logement 2023, exploitation principale | insee.fr (DS_RP_LOGEMENT_PRINC_2023) | Licence Ouverte 2.0 | CSV format long + métadonnées | 48 617 lignes (Aisne) → 797 communes × 17 colonnes | `GEO` → `code_insee` |
| Base de données | BDNB open (CSTB), millésime 2026-02.b, département 02 | bdnb.io (téléchargement par département) | à confirmer | GeoPackage (SQLite), 1,6 Go | 130 992 DPE liés à un bâtiment | `identifiant_dpe` = `numero_dpe` |
| Big data | DPE logements existants — base complète France | data.ademe.fr — `dpe03existant` | Licence Ouverte 2.0 | Parquet (échantillon) ; lecture complète PySpark sur Colab | **16 187 729 lignes** au total (15/12/2026) ; échantillon novembre 2026 : 198 313 lignes | `numero_dpe`, `code_insee_ban` |

## Scraping — sites candidats (robots.txt vérifié le 15/12/2026)

| Page | robots.txt | Champs visés | Licence |
|---|---|---|---|
| fr.wikipedia.org/wiki/Liste_des_communes_de_l'Aisne | OK (HTTP 200) | code INSEE, population, superficie, densité | CC BY-SA 4.0 |
| Fiches communes Wikipédia (ex. Belleu, Soissons) | OK (HTTP 200) | altitude min / max | CC BY-SA 4.0 |

- Pas de crawl-delay imposé : `DOWNLOAD_DELAY = 1` dans Scrapy par politesse
- User-Agent identifié (contact dans `.env`, variable `SCRAPER_CONTACT`)
- Données à vérifier dans le HTML (clic droit → « Afficher le code source »)
- Robot Scrapy à écrire après le cours du 4 janvier

## Premiers résultats (notebook `01_exploration.ipynb`)
- Jointure DPE × communes × météo : **100 %** (18 lignes sans commune)
- Jointure DPE × INSEE : 100 % ; DPE × BDNB : **81,7 %** (83-90 % de 2021 à 2025, 67 % en 2026 → millésime BDNB 2026-02 + géocodage)
- Cible déséquilibrée : A 0,5 %, B 2,2 %, C 23,6 %, D 36,2 %, E 22,0 %, F 9,6 %, G 5,8 %
- Nettoyage : surfaces hors 9-500 m² retirées, `periode_construction` à la place de `annee_construction` (39 % manquants)
- Fuite de données exclue : `etiquette_ges`, `conso_*` ; dans la BDNB : `dpe_mix_arrete_*`, `audit_energetique_*`, `rpls_*classe*`, `dpe_ter_*`

| F1 macro (HistGradientBoosting) | DPE + météo | + INSEE | + BDNB |
|---|---|---|---|
| Étiquette (6 classes) — dummy 0,089 | 0,382 | 0,381 | **0,421** |
| Passoire F/G — dummy 0,458 | 0,642 | 0,646 | **0,660** |

Avec BDNB : bonne classe exacte 46,0 %, **à ±1 classe 78,3 %**, écart moyen 0,86 classe.
L'INSEE (moyennes communales) n'apporte rien ; la BDNB (données du bâtiment) apporte le vrai gain.

## RGPD / licences (registre du 8 février)
- DPE : contient des adresses → ne garder que la commune ; ni adresse ni numéro de DPE affichés dans l'application ; aucune réidentification
- BDNB : ne pas exploiter la table `proprietaire` ni les adresses
- Wikipédia (CC BY-SA) : citer ; publier la table dérivée sous CC BY-SA
- Open-Meteo : citer « Weather data by Open-Meteo.com »
- Citer toutes les sources dans l'application et dans ce README

## Lancer
```bash
pip install -r requirements.txt
python src/api_dpe.py --dep 02                    # -> data/raw/dpe_api_02.jsonl
python src/api_communes_meteo.py --dep 02 --year 2025
python src/fichier_insee.py data/raw/DS_RP_LOGEMENT_PRINC_2023_data.csv --dep 02
python src/bdd_bdnb.py data/raw/gpkg/bdnb.gpkg    # requête : sql/extract_bdnb.sql
python src/check_robots.py                        # nécessite SCRAPER_CONTACT dans .env
python src/bigdata_echantillon_api.py --debut 2026-11-01 --fin 2026-11-30   # échantillon big data
python src/bigdata_sample.py data/raw/<export_dpe>.csv --dep 02             # si export CSV complet disponible
```
Puis `notebooks/01_exploration.ipynb`.

## Checklist 4 janvier
- [x] Sujet en 2 phrases
- [x] Tableau des sources rempli pour les 5 types, licences comprises (BDNB : licence à confirmer)
- [x] `data/raw/` complet : réponses d'API, fichier INSEE, base BDNB, échantillon big data
- [x] Notebook d'exploration : lignes, colonnes, manquants, jointures, modèle de référence
- [x] Sites à scraper avec robots.txt vérifié
- [x] Questions ouvertes ci-dessous

## Questions ouvertes pour le formateur
1. L'API et le big data viennent tous deux de l'ADEME (même jeu DPE) : accepté comme 2 sources distinctes puisque les techniques diffèrent ? Sinon, alternative big data : DVF.
2. Big data : l'export CSV complet (16 M lignes) se bloque depuis la vue tableau ; échantillon d'un mois via l'API. Lecture complète prévue sur Colab : quelle méthode d'accès (fichier sur Drive, API) ?
3. BDNB : la licence de la version open convient-elle à un affichage public dans l'application ?
4. Périmètre : Aisne pour l'API et le prototype, France entière en Spark sur Colab — OK ?
5. Cible : 6 classes (F1 0,421, 78 % à ±1 classe) ou binaire passoire F/G (F1 0,660) ?
6. Les variables du DPE lui-même (isolation, type de chauffage détaillé) sont-elles admises si l'utilisateur les connaît, ou faut-il rester sur des données disponibles sans visite ?
