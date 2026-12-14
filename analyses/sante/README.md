# Santé · Accessibilité aux médecins généralistes (DREES APL)

> **Version française** · [English version below](#english-version)

**Question :** Où l'accessibilité potentielle localisée (APL 2024) aux médecins généralistes est-elle la plus faible ? Comment évolue-t-elle entre 2022 et 2024, quel est l'impact démographique du départ des médecins de plus de 65 ans (ou 60 ans), et comment se répartit-elle selon la pauvreté communale (Filosofi 2021) et les QPV ?

Cette étude normalise les trois feuilles du classeur officiel de la **DREES** (`APL 2022`, `APL 2023`, `APL 2024`) dans un pipeline reproductible **DuckDB + Python**, en respectant les règles de pondération et les limites territoriales.

---

## Données

Voir [SOURCES.md](SOURCES.md), [MANIFEST.json](MANIFEST.json) et [`../../core/MANIFEST.json`](../../core/MANIFEST.json) pour les URL exactes, empreintes SHA-256 et dates de téléchargement.

| Source | Producteur | Volume traité | Clé de jointure | Licence |
|---|---|---|---|---|
| APL médecins généralistes (`2022–2024`) | DREES | `104 808` lignes (`34 890` communes en 2024) | `code_commune`, `millesime` | Licence Ouverte v2.0 |
| COG 2026 (`v_commune_2026`) | INSEE | `37 496` lignes (`COM` + `ARM`) | `com` | Licence Ouverte v2.0 |
| Filosofi 2021 (géo 2025) | INSEE | `833 400` lignes (`CONF_STATUS = 'F'` ou `'C'`) | `geo` (`GEO_OBJECT = 'COM'`) | Licence Ouverte v2.0 |
| Liste QPV 2024 (COG 2025) | ANCT | `834` communes distinctes | `com` | Licence Ouverte v2.0 (`fr-lo`) |

## Méthode et limites

- **Nettoyage du classeur Excel (`src/ingest.py`) :** dans chaque feuille (`APL 2022`–`2024`), l'en-tête réel est à la ligne 9 et les données débutent à la ligne 11 ; seules les lignes avec code INSEE valide à 5 caractères (`^\d{5}$|^2[AB]\d{3}$`) sont conservées (`0` orphelin contre le COG `COM + ARM` en 2024, `sql/01_qa_couverture.sql`).
- **Pondération obligatoire :** conformément à la note méthodologique de la DREES, toute moyenne agrégée (nationale ou départementale) est **pondérée par la population standardisée** (`SUM(apl * pop_std) / SUM(pop_std)`), tandis que la population non standardisée sert aux distributions par décile.
- **Pas de seuil normatif inventé :** aucun seuil arbitraire de « désert médical » n'est utilisé ; l'analyse présente les déciles et les écarts relatifs (`sql/02_deciles_apl_2024.sql`).
- **Champ géographique :** France **hors Mayotte** (`976`). Filosofi 2021 exclut la Guadeloupe (`971`), la Guyane (`973`) et Mayotte (`976`), et masque le taux de pauvreté de `30 539` petites communes sous secret statistique (`CONF_STATUS = 'C'`, jamais imputées à zéro).

## Résultats (calculés par SQL)

1. **Érosion continue et falaise démographique (`sql/03_evolution_et_relevo_65.sql`) :** l'APL moyen pondéré recule légèrement de **3,789** (2022) à **3,745** (2023) puis **3,722** consultations accessibles par habitant standardisé en 2024. En restreignant l'offre aux généralistes de **65 ans et moins**, l'APL national 2024 chute de **−12,4 %** (à **3,259**) ; avec le seuil de **60 ans et moins**, la baisse atteint **−27,6 %** (à **2,696**).
2. **Fortes disparités départementales (`sql/04_ranking_departemental_pondere.sql`) :** sur les 100 départements couverts (hors Mayotte), l'APL moyen pondéré 2024 varie de **1,76** en Guyane (`973`), **2,26** dans le Cher (`18`), **2,31** en Seine-et-Marne (`77`), **2,36** en Eure-et-Loir (`28`) et **2,37** dans le Val-d'Oise (`95`) jusqu'à **5,44** à La Réunion (`974`) et **5,50** à Paris (`75`). Les baisses les plus marquées au seuil ≤ 65 ans touchent les Alpes-de-Haute-Provence (`04` : **−21,0 %**), la Corse-du-Sud (`2A` : **−20,5 %**), la Guyane (`973` : **−19,8 %**), la Martinique (`972` : **−19,8 %**) et les Alpes-Maritimes (`06` : **−19,6 %**).

![Accessibilité aux généralistes (APL 2024) : impact du départ des > 65 ans](outputs/figures/01_apl_total_vs_65_departements.png)

3. **Distribution communale par déciles (`sql/02_deciles_apl_2024.sql`) :** les 10 % de communes les moins dotées (D1, `3 489` communes, `1,45` million d'habitants) ont un APL ≤ **1,39** (moyenne pondérée **0,97**, tombant à **0,80** pour les médecins ≤ 65 ans), contre **5,41** dans le décile supérieur (D10, `18,6` millions d'habitants).

![Distribution communale de l'APL 2024 par décile](outputs/figures/02_deciles_apl_2024_distribution.png)

4. **Territoire, pauvreté et QPV (`sql/05_apl_pauvrete_qpv.sql`) :** hors QPV, le quartile le plus pauvre (Q4, `520` communes) affiche un APL pondéré plus faible (**3,43** total ; **2,90** ≤ 65 ans) que les quartiles intermédiaires (**3,70–3,74**), et les `30 517` petites communes sous secret statistique Filosofi ont une médiane à **2,76**. À l'inverse, les communes avec QPV (majoritairement urbaines) gardent un APL pondéré plus élevé (**4,08** en Q3–Q4), rappelant que la faible accessibilité aux généralistes touche fortement les territoires ruraux et périurbains.

![APL 2024 selon la pauvreté communale et la présence de QPV](outputs/figures/03_apl_territoire_qpv_pauvrete.png)

## Comment reproduire

```bash
# Depuis la racine du dépôt france-open-data
uv sync --python 3.12
uv run python analyses/sante/src/ingest.py
uv run python analyses/sante/src/run_queries.py
uv run python analyses/sante/src/make_figures.py
uv run pytest -v
```

---

<a id="english-version"></a>

# Health · General Practitioner Accessibility (DREES APL)

**Question:** Where is potential localized accessibility (APL 2024) to general practitioners lowest? How did it evolve from 2022 to 2024, how steep is the drop when restricting to GPs aged ≤ 65 (or ≤ 60), and how does it vary across communal poverty (Filosofi 2021) and QPV status?

## Data & Method

- **Sources:** see [SOURCES.md](SOURCES.md), [MANIFEST.json](MANIFEST.json), and [`../../core/MANIFEST.json`](../../core/MANIFEST.json).
- **Excel normalization (`src/ingest.py`):** parses `APL 2022`, `APL 2023`, and `APL 2024` (headers at row 9, data from row 11) into a single tidy Parquet table (`104,808` rows, `34,890` communes in 2024, `0` orphans against COG `COM + ARM`).
- **Weighting:** per DREES guidance, aggregated APL means are weighted by `pop_standardisee`, while `pop_totale` is used for quantiles. No arbitrary "medical desert" cutoff is invented.
- **Scope:** France excluding Mayotte (`976`). Filosofi 2021 excludes `971`, `973`, `976` and suppresses poverty rates for `30,539` small communes (`CONF_STATUS = 'C'`, never imputed to zero).

## Findings (computed via SQL)

1. **2022–2024 trend & demographic cliff (`sql/03_evolution_et_relevo_65.sql`):** weighted national APL edged down from **3.789** (2022) to **3.745** (2023) and **3.722** (2024). Restricting to GPs aged **≤ 65** cuts 2024 APL by **−12.4%** (to **3.259**); restricting to **≤ 60** cuts it by **−27.6%** (to **2.696**).
2. **Departmental spread (`sql/04_ranking_departemental_pondere.sql`):** across 100 departments, 2024 weighted APL ranges from **1.76** in Guyane (`973`) and **2.26–2.37** in Cher (`18`), Seine-et-Marne (`77`), Eure-et-Loir (`28`), and Val-d'Oise (`95`), up to **5.44** in La Réunion (`974`) and **5.50** in Paris (`75`). Steepest ≤ 65 drops appear in `04` (**−21.0%**), `2A` (**−20.5%**), `973` (**−19.8%**), `972` (**−19.8%**), and `06` (**−19.6%**).
3. **Communal deciles (`sql/02_deciles_apl_2024.sql`):** the bottom 10% of communes (D1, `1.45M` inhabitants) have APL ≤ **1.39** (weighted mean **0.97**, dropping to **0.80** for GPs ≤ 65), versus **5.41** in D10 (`18.6M` inhabitants).
4. **Poverty & QPV (`sql/05_apl_pauvrete_qpv.sql`):** outside QPV communes, the poorest quartile (`Q4`) has lower weighted APL (**3.43** total; **2.90** ≤ 65) than mid-quartiles (**3.70–3.74**), and small secrecy-protected communes have a median APL of **2.76** — whereas predominantly urban QPV communes show higher weighted APL (**4.08** in Q3–Q4).

## How to reproduce

```bash
uv sync --python 3.12
uv run python analyses/sante/src/ingest.py
uv run python analyses/sante/src/run_queries.py
uv run python analyses/sante/src/make_figures.py
uv run pytest -v
```

## Retours & améliorations / Feedback & improvements

Vos remarques méthodologiques, suggestions SQL ou corrections sont les bienvenues via une [Issue GitHub](https://github.com/CynarJulep/france-open-data/issues) ou une Pull Request. / Methodological feedback, SQL suggestions, and pull requests are welcome via [GitHub Issues](https://github.com/CynarJulep/france-open-data/issues).

---

## Licences

- **Code:** MIT License (© 2026 CynarJulep).
- **Données / Data:** DREES, INSEE (COG, Filosofi), ANCT (QPV) — *Licence Ouverte / Open Licence v2.0*.
