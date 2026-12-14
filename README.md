# France Open Data — DuckDB & Python Toolkit

<p align="left">
  <a href="https://github.com/CynarJulep/france-open-data/actions/workflows/ci.yml"><img src="https://github.com/CynarJulep/france-open-data/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=000" alt="DuckDB" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-365c45" alt="MIT License" /></a>
</p>

> **Version française** · [English version below](#english-version)

Boîte à outils open-source et collection vivante d'analyses reproductibles en **SQL (DuckDB)** et **Python** sur les données publiques françaises (INSEE, DEPP, DREES, SSMSI, ANCT, et prochainement ANJ).

L'objectif est de fournir des pipelines propres, documentés et réutilisables pour croiser des données administratives françaises sans approximations : jointures strictes sur le **Code Officiel Géographique (COG)**, conservation explicite du secret statistique (`CONF_STATUS`, `est_diffuse`), traçabilité SHA-256 des sources et respect des licences.

---

## Aperçu · Éducation (DEPP : IPS, IVAC & Territoire)

La première étude disponible ([`analyses/education`](analyses/education/README.md)) croise l'Indice de position sociale (IPS `2024-2025`), la valeur ajoutée au DNB (`IVAC 2025`), la pauvreté communale (`Filosofi 2021`) et les quartiers prioritaires (`QPV 2024`).

| Écart public / privé par académie | Inscription territoriale (QPV & pauvreté) |
|---|---|
| ![Écart d'IPS moyen public vs privé par académie](analyses/education/outputs/figures/02_gap_public_prive_academies.png) | ![Inscription territoriale de l'IPS : QPV et pauvreté communale](analyses/education/outputs/figures/03_ips_territoire_qpv_pauvrete.png) |

→ Note méthodologique complète et 7 requêtes SQL : [**analyses/education/README.md**](analyses/education/README.md)

---

## Architecture et modules

| Module | Rôle | Sources principales | Statut |
|---|---|---|---|
| [`core/`](core/referentiels.py) | Téléchargement atomique, manifeste SHA-256 et normalisation des référentiels nationaux | COG INSEE 2026 · Filosofi 2021 · QPV 2024 (ANCT) | **Actif** |
| [`analyses/education/`](analyses/education/README.md) | Origine sociale (IPS), valeur ajoutée au DNB (IVAC) et territoire | DEPP + `core/` | **Actif** |
| [`analyses/sante/`](analyses/sante/README.md) | Accessibilité potentielle localisée (APL) aux médecins généralistes et relève démographique | DREES + `core/` | **Actif** |
| [`analyses/securite/`](analyses/securite/README.md) | Délinquance enregistrée à l'échelle communale (2016–2025) et secret statistique | SSMSI + `core/` | **Actif** |
| `analyses/jeux-en-ligne/` | Marché des jeux en ligne (2010–2025) et densités départementales | ANJ + Filosofi | Roadmap |

## Comment réutiliser ce dépôt (fork & adaptation)

Que vous soyez data analyst, chercheur(se), journaliste de données ou développeur(se) civic-tech, vous pouvez forker ou réutiliser directement :

1. **Les référentiels prêts à l'emploi (`core/referentiels.py`) :** un seul script télécharge et convertit en Parquet le **COG 2026** (`COM` et `ARM`), **Filosofi 2021** (en préservant `CONF_STATUS = 'C'` sans jamais imputer `0`) et la **liste QPV 2024** (éclatement propre de `insee_com` multi-communes).
2. **Des requêtes SQL DuckDB lisibles (`analyses/*/sql/`) :** CTE nommées, fonctions de fenêtre (`NTILE`, `PERCENT_RANK`, `LAG`) et requêtes d'audit (`01_qa_et_couverture.sql`) pour mesurer les codes orphelins avant toute analyse.
3. **Une hygiène stricte des licences et des bruts :** `data/raw/` et `data/processed/` restent hors Git ; chaque source est enregistrée dans `MANIFEST.json` (URL finale, taille en octets, SHA-256, licence, date UTC).

## Démarrage rapide

L'environnement Python est géré avec `uv` (Python 3.12).

```bash
git clone https://github.com/CynarJulep/france-open-data.git
cd france-open-data
uv sync --python 3.12

# Télécharger les référentiels + données DEPP et générer les Parquet
uv run python analyses/education/src/ingest.py

# Exécuter les 7 requêtes DuckDB et régénérer les figures
uv run python analyses/education/src/run_queries.py
uv run python analyses/education/src/make_figures.py

# Lancer la suite de tests
uv run pytest -v
```

## Contribuer, commenter et proposer des améliorations

Ce projet est en développement continu par [@CynarJulep](https://github.com/CynarJulep) et ouvert aux retours :

- **Issues :** signaler une rupture d'URL, un cas limite géographique (`COM`/`ARM`/DOM), une amélioration SQL ou une précision méthodologique.
- **Pull Requests & Forks :** n'hésitez pas à forker le dépôt pour vos propres croisements ou à proposer des correctifs de code, de tests ou de documentation.

---

<a id="english-version"></a>

# France Open Data — DuckDB & Python Toolkit

Open-source toolkit and living collection of reproducible **SQL (DuckDB)** and **Python** analyses on official French public datasets (INSEE, DEPP, DREES, SSMSI, ANCT, with ANJ on the roadmap).

The goal is to provide clean, well-documented, reusable pipelines for working with French administrative data without shortcuts: strict joins on the **Official Geographic Code (COG)**, explicit handling of statistical secrecy (`CONF_STATUS`, `est_diffuse`), SHA-256 source manifests, and clear licence boundaries.

## Preview · Education (DEPP: IPS, IVAC & Territory)

The first module ([`analyses/education`](analyses/education/README.md)) joins lower-secondary social position scores (`IPS 2024–2025`), DNB *valeur ajoutée* (`IVAC 2025`), communal poverty rates (`Filosofi 2021`), and priority neighborhoods (`QPV 2024`).

→ Full methodological note and 7 DuckDB SQL queries: [**analyses/education/README.md**](analyses/education/README.md)

## Modules

| Module | Purpose | Main sources | Status |
|---|---|---|---|
| [`core/`](core/referentiels.py) | Atomic downloaders, SHA-256 manifest, and normalized national referentials | INSEE COG 2026 · Filosofi 2021 · QPV 2024 (ANCT) | **Live** |
| [`analyses/education/`](analyses/education/README.md) | Student social background (IPS), DNB value-added (IVAC), and territory | DEPP + `core/` | **Live** |
| [`analyses/sante/`](analyses/sante/README.md) | Potential localized accessibility (APL) to GPs and ≤ 65 demographic cliff | DREES + `core/` | **Live** |
| [`analyses/securite/`](analyses/securite/README.md) | Recorded crime at commune level (2016–2025) & statistical secrecy | SSMSI + `core/` | **Live** |
| `analyses/jeux-en-ligne/` | Online gambling market (2010–2025) & departmental densities | ANJ + Filosofi | Roadmap |

## How to reuse, fork, and adapt

Whether you are a data analyst, researcher, data journalist, or civic-tech developer, you can reuse:

1. **Ready-to-use national referentials (`core/referentiels.py`):** one command fetches and normalizes **COG 2026** (`COM` & `ARM`), **Filosofi 2021** (keeping `CONF_STATUS = 'C'` as NULL, never `0`), and **QPV 2024** (splitting multi-commune `insee_com` strings cleanly).
2. **Readable DuckDB SQL (`analyses/*/sql/`):** named CTEs, window functions (`NTILE`, `PERCENT_RANK`, `LAG`), and QA coverage checks (`01_qa_et_couverture.sql`) to audit unmatched keys before drawing conclusions.
3. **Strict provenance & licence hygiene:** `data/raw/` and `data/processed/` stay out of Git, while every download is logged in `MANIFEST.json` (final URL, byte size, SHA-256, licence, UTC timestamp).

## Quickstart

```bash
git clone https://github.com/CynarJulep/france-open-data.git
cd france-open-data
uv sync --python 3.12

uv run python analyses/education/src/ingest.py
uv run python analyses/education/src/run_queries.py
uv run python analyses/education/src/make_figures.py
uv run pytest -v
```

## Feedback, Issues & Contributions

Maintained by [@CynarJulep](https://github.com/CynarJulep). Methodological critiques, SQL improvements, edge-case reports (`COM`/`ARM`/DOM), and pull requests are welcome via [GitHub Issues](https://github.com/CynarJulep/france-open-data/issues) and PRs.

---

## Licences & attribution

- **Code:** [MIT License](LICENSE) (© 2026 CynarJulep).
- **Public datasets:** *Licence Ouverte / Open Licence v2.0* (DEPP, INSEE, ANCT — see `SOURCES.md` in each module).
