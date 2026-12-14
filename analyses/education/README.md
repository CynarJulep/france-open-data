# Éducation · Inégalités scolaires et territoire (DEPP)

> **Version française** · [English version below](#english-version)

**Question :** Comment se répartit l'origine sociale des élèves entre collèges (IPS DEPP, secteur public/privé, académie, pauvreté communale et QPV) ? La *valeur ajoutée* au DNB est-elle associée à l'IPS, ou observe-t-on des écarts notables entre établissements ?

Cette étude croise les indicateurs officiels de la **DEPP** (IPS et valeur ajoutée des collèges) avec les référentiels territoriaux de l'**INSEE** (COG 2026, Filosofi 2021) et de l'**ANCT** (QPV 2024) dans un pipeline reproductible en **DuckDB + Python**.

---

## Données

Voir [SOURCES.md](SOURCES.md), [MANIFEST.json](MANIFEST.json) et [`../../core/MANIFEST.json`](../../core/MANIFEST.json) pour les URL exactes, empreintes SHA-256 et dates de téléchargement.

| Source | Producteur | Volume traité | Clé de jointure | Licence |
|---|---|---|---|---|
| IPS collèges (`ap2023`) | DEPP | 21 061 lignes (`2023-2024` à `2025-2026`) | `uai`, `code_commune` | Licence Ouverte v2.0 *(portail éducation)* |
| IVAC collèges | DEPP | 26 869 lignes (sessions `2022`–`2025`) | `uai` *(sans code commune)* | Licence Ouverte v2.0 |
| COG 2026 (`v_commune_2026`) | INSEE | 37 496 lignes (`34 875 COM`, `45 ARM`) | `com` | Licence Ouverte v2.0 |
| Filosofi 2021 (géo 2025) | INSEE | 833 400 lignes (`CONF_STATUS = 'F'` ou `'C'`) | `geo` (`GEO_OBJECT = 'COM'`) | Licence Ouverte v2.0 |
| Liste QPV 2024 (COG 2025) | ANCT | 834 communes distinctes | `com` *(nettoyé)* | Licence Ouverte v2.0 (`fr-lo`) |

## Méthode et limites

- **Appariement temporel (`sql/01_qa_et_couverture.sql`) :** la rentrée IPS `2024-2025` (6 987 collèges, 1 IPS manquant) est appariée par **UAI** à la session IVAC `2025` (6 816 collèges, 100 % appariés à un IPS ; 171 collèges IPS sans IVAC 2025). La rentrée `2025-2026` n'est pas croisée avec un IVAC 2026 inexistant dans ce jeu.
- **Géographie :** `IVAC` ne contenant que le nom de la commune, le code INSEE provient de la table `IPS`. Contre le COG 2026 (`COM` + `ARM`, Paris/Lyon/Marseille étant codés en `ARM`), seuls 9 établissements sur 6 987 restent hors référentiel.
- **Seuils et ruptures DEPP :** ne pas sur-interpréter des variations d'IPS inférieures ou égales à **3 points** (`sql/06_panel_ips_lag.sql`). Rupture de série en 2022 (non comparé à 2016–2021).
- **QPV et Filosofi :** le drapeau QPV indique que la *commune* contient au moins un QPV, et non la part d'élèves résidant en QPV. Filosofi 2021 exclut la Guadeloupe (`971`), la Guyane (`973`) et Mayotte (`976`), et les cellules sous secret statistique (`CONF_STATUS = 'C'`) ne sont jamais imputées à zéro.
- **Lecture descriptive :** aucune relation causale n'est affirmée entre IPS, territoire et valeur ajoutée.

## Résultats (calculés par SQL)

1. **Écart public / privé généralisé (`sql/03_gap_public_prive.sql`) :** sur la rentrée `2024-2025`, l'IPS moyen du secteur privé sous contrat dépasse celui du public dans toutes les académies, avec un écart moyen de **+21,3 points** (de **+7,2 pts** à Besançon à **+37,7 pts** en Guyane, **+34,5 pts** à La Réunion, **+32,2 pts** à Versailles, **+30,4 pts** à Créteil et **+29,1 pts** à Paris).

![Écart d'IPS moyen public vs privé par académie](outputs/figures/02_gap_public_prive_academies.png)

2. **IPS et valeur ajoutée au DNB (`sql/04_ips_vs_valeur_ajoutee.sql`) :** sur les 6 202 collèges disposant à la fois de l'IPS (`2024-2025`) et d'une VA DNB (`2025`), le taux de réussite brut passe de **75,29 %** dans le 1er décile d'IPS (D1) à **96,68 %** dans le 10e décile (D10). En revanche, la *valeur ajoutée* moyenne ne suit pas mécaniquement l'IPS : elle est même positive en D1 (**+3,63 pts**, médiane **+3,0**, avec **53,6 %** des collèges à VA ≥ +3 pts) et proche de zéro ou légèrement négative dans les déciles intermédiaires (**−1,9 à −1,16 pt** entre D2 et D8).

![IPS et valeur ajoutée au DNB par secteur](outputs/figures/01_ips_vs_va_dnb.png)

3. **Concentration territoriale dans le décile inférieur (`sql/07_concentration_decile_inferieur.sql` et `sql/05_territorio_filosofi_qpv.sql`) :** **21,3 %** des collèges situés dans une commune contenant au moins un QPV (602 sur 2 821, IPS médian **97,8**) appartiennent au 1er décile national d'IPS, contre **2,3 %** dans les communes sans QPV (97 sur 4 165, IPS médian **105,8**). L'IPS moyen décroît également avec le taux de pauvreté communal Filosofi 2021 (de **116,21** dans le quartile le moins pauvre sans QPV à **93,81** dans le quartile le plus pauvre avec QPV).

![Inscription territoriale de l'IPS : QPV et pauvreté communale](outputs/figures/03_ips_territoire_qpv_pauvrete.png)

4. **Stabilité interannuelle du panel (`sql/06_panel_ips_lag.sql`) :** d'une rentrée à l'autre, **89,3 %** des collèges en `2024-2025` (6 228 sur 6 972) et **92,0 %** en `2025-2026` (6 418 sur 6 977) présentent une variation d'IPS dans la bande **±3 points** recommandée par la DEPP.

## Comment reproduire

```bash
# Depuis la racine du dépôt france-open-data
uv sync --python 3.12
uv run python analyses/education/src/ingest.py
uv run python analyses/education/src/run_queries.py
uv run python analyses/education/src/make_figures.py
uv run pytest -v
```

---

<a id="english-version"></a>

# Education · School Inequalities and Territory (DEPP)

**Question:** How is students' social background (DEPP IPS) distributed across French *collèges* by sector, *académie*, communal poverty rate, and priority neighborhoods (QPV)? Is DNB *valeur ajoutée* associated with IPS, or do schools deviate?

This analysis joins official **DEPP** school indicators (IPS and IVAC value-added) with **INSEE** (COG 2026, Filosofi 2021) and **ANCT** (QPV 2024) territorial tables inside a reproducible **DuckDB + Python** pipeline.

## Data & Method

- **Sources:** see [SOURCES.md](SOURCES.md), [MANIFEST.json](MANIFEST.json), and [`../../core/MANIFEST.json`](../../core/MANIFEST.json) for URLs, SHA-256 digests, and licences.
- **Temporal & key alignment (`sql/01_qa_et_couverture.sql`):** `2024-2025` IPS (`6,987` schools, `1` missing IPS) is joined on **UAI** to `2025` IVAC (`6,816` schools, 100% matched to IPS; `171` IPS schools without IVAC 2025). Communal INSEE codes come from IPS (`IVAC` only provides commune names). Against COG 2026 (`COM` + `ARM`), only `9` out of `6,987` schools are unmatched.
- **Limits:** DEPP advises against over-interpreting IPS changes ≤ **3 points**; series break in 2022; QPV is a commune-level flag ("at least one QPV in the commune"), not student share; Filosofi 2021 excludes Guadeloupe (`971`), French Guiana (`973`), and Mayotte (`976`), and `CONF_STATUS = 'C'` cells are never imputed to zero.

## Findings (computed via SQL)

1. **Public–private gap across every academy (`sql/03_gap_public_prive.sql`):** in `2024-2025`, private *sous contrat* schools have a higher mean IPS than public schools in every academy, with a mean gap of **+21.3 points** (from **+7.2 pts** in Besançon up to **+37.7 pts** in Guyane, **+34.5 pts** in La Réunion, **+32.2 pts** in Versailles, **+30.4 pts** in Créteil, and **+29.1 pts** in Paris).
2. **IPS vs DNB *valeur ajoutée* (`sql/04_ips_vs_valeur_ajoutee.sql`):** across `6,202` matched schools, raw DNB pass rate rises from **75.29%** in the bottom IPS decile (D1) to **96.68%** in the top decile (D10), whereas mean *valeur ajoutée* is positive in D1 (**+3.63 pts**, median **+3.0**, **53.6%** with VA ≥ +3 pts) and near zero or slightly negative across mid-deciles (**−1.9 to −1.16 pts** in D2–D8).
3. **Territorial concentration (`sql/07_concentration_decile_inferieur.sql` & `sql/05_territorio_filosofi_qpv.sql`):** **21.3%** of schools in communes with at least one QPV (`602 / 2,821`, median IPS **97.8**) fall in the bottom national IPS decile (D1), versus **2.3%** in non-QPV communes (`97 / 4,165`, median IPS **105.8**).
4. **Year-over-year stability (`sql/06_panel_ips_lag.sql`):** **89.3%** of schools in `2024-2025` (`6,228 / 6,972`) and **92.0%** in `2025-2026` (`6,418 / 6,977`) stay within DEPP's **±3 point** stability band.

## How to reproduce

```bash
uv sync --python 3.12
uv run python analyses/education/src/ingest.py
uv run python analyses/education/src/run_queries.py
uv run python analyses/education/src/make_figures.py
uv run pytest -v
```

## Retours & améliorations / Feedback & improvements

Vos remarques méthodologiques, suggestions SQL ou corrections sont les bienvenues via une [Issue GitHub](https://github.com/CynarJulep/france-open-data/issues) ou une Pull Request. / Methodological feedback, SQL suggestions, and pull requests are welcome via [GitHub Issues](https://github.com/CynarJulep/france-open-data/issues).

---

## Licences

- **Code:** MIT License (© 2026 CynarJulep).
- **Données / Data:** DEPP (`data.education.gouv.fr`), INSEE (COG, Filosofi), ANCT (QPV) — *Licence Ouverte / Open Licence v2.0*.
