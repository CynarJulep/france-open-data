# Sécurité · Délinquance enregistrée et territoires (SSMSI)

> **Version française** · [English version below](#english-version)

**Question :** Comment la délinquance *enregistrée* par la police et la gendarmerie nationales (2016–2025) se concentre-t-elle à l'échelle communale ? Quels indicateurs progressent ou reculent sur dix ans, et quelle relation descriptive observe-t-on avec la présence de quartiers prioritaires (QPV) ?

> [!WARNING]
> **Précautions méthodologiques obligatoires (SSMSI) :**
> 1. **Délinquance enregistrée ≠ délinquance réelle :** ces chiffres mesurent les faits *constatés et enregistrés* par les forces de sécurité (qui dépendent aussi de la propension à déposer plainte et de l'activité des services).
> 2. **Secret statistique (`ndiff`) :** sur `5 238 000` lignes communales, `2 425 872` sont non diffusées (`est_diffuse = 'ndiff'`, `nombre` null). **Un `ndiff` n'est jamais imputé à zéro.** Les colonnes `complement_info_*` sont des moyennes départementales, pas des valeurs communales.
> 3. **Non-additivité des unités de compte :** les 15 indicateurs utilisent 5 unités distinctes (`Infraction`, `Victime`, `Victime entendue`, `Mis en cause`, `Véhicule`). Il est interdit de les additionner dans un « indice global de délinquance ».
> 4. **Dénominateur spécifique des cambriolages :** `Cambriolages de logement` est rapporté à **1 000 logements** (`insee_log`), et non à la population.

---

## Données

Voir [SOURCES.md](SOURCES.md), [MANIFEST.json](MANIFEST.json) et [`../../core/MANIFEST.json`](../../core/MANIFEST.json) pour les URL exactes, empreintes SHA-256 et dates de téléchargement.

| Source | Producteur | Volume traité | Clé de jointure | Licence |
|---|---|---|---|---|
| Base communale SSMSI (`2016–2025`) | Ministère de l'Intérieur — SSMSI | `5 238 000` lignes (`34 920` communes, `15` indicateurs) | `codgeo_2026`, `annee` | Licence Ouverte v2.0 (`lov2`) |
| Base départementale SSMSI (`2016–2025`) | Ministère de l'Intérieur — SSMSI | `18 180` lignes (inclut homicides) | `code_departement`, `annee` | Licence Ouverte v2.0 (`lov2`) |
| COG 2026 (`v_commune_2026`) | INSEE | `37 496` lignes (`0` orphelin contre `COM + ARM`) | `com` | Licence Ouverte v2.0 |
| Filosofi 2021 (géo 2025) & QPV 2024 | INSEE / ANCT | `834` communes QPV | `geo` / `com` | Licence Ouverte v2.0 |

## Résultats (calculés par SQL)

1. **Forte concentration territoriale (`sql/02_concentration_communes_2025.sql`) :** en 2025, sur les seules communes diffusées (`est_diffuse = 'diff'`), les **5 %** de communes concentrant le plus de faits regroupent **56,6 %** des *escroqueries* (`Victime`), **58,6 %** des *cambriolages de logement* (`Infraction`), **61,3 %** des *violences physiques intrafamiliales* (`Victime`), **79,2 %** des *vols de véhicule* (`Véhicule`) et **88,4 %** de l'*usage de stupéfiants* (`Mis en cause`).

![Concentration communale des faits enregistrés en 2025](outputs/figures/01_concentration_communes_2025.png)

2. **Divergence des trajectoires nationales (`sql/03_evolution_nationale_2016_2025.sql`) :** calculées sur la base départementale (sans troncature liée au secret communal), les séries 2016–2025 montrent une hausse marquée des *violences sexuelles* enregistrées (indice **254,5** en 2025, `132 143` victimes), des *violences physiques intrafamiliales* (indice **225,5**, `256 681` victimes) et des *escroqueries et fraudes aux moyens de paiement* (indice **178,6**, `445 463` victimes), tandis que reculent les *vols violents sans arme* (indice **51,9**, `49 193` infractions), les *vols de véhicule* (indice **75,7**, `124 816` véhicules) et les *cambriolages de logement* (indice **85,0**, `211 596` infractions).

![Évolution nationale de quatre indicateurs enregistrés 2016–2025](outputs/figures/02_evolution_indicateurs_2016_2025.png)

3. **Cambriolages rapportés aux logements (`sql/04_cambriolages_logements_2025.sql`) :** sur les `10 664` communes diffusées en 2025 pour cet indicateur, le taux recalculé par `1 000` logements `insee_log` concorde avec `taux_pour_mille` (écart max `0,0457`). Les 5 premiers déciles de communes diffusées ont un taux médian nul (`0,00 ‰`, soit des communes sans fait constaté sur 3 ans consécutifs), contre **12,28 ‰** logements dans le décile supérieur (D10).
4. **Comparaison descriptive avec QPV (`sql/05_territoire_pauvrete_qpv_2025.sql`) :** en 2025, parmi les communes diffusées, les taux médians pour `1 000` sont plus élevés dans les communes contenant au moins un QPV que dans les communes sans QPV (*escroqueries* : **6,15 ‰** vs **5,30 ‰** ; *cambriolages* : **5,32 ‰** logements vs **0,00 ‰** ; *violences intrafamiliales* : **4,58 ‰** vs **0,00 ‰** ; *vols de véhicule* : **1,96 ‰** vs **0,00 ‰**). Cette comparaison descriptive ne mesure aucune causalité et dépend du seuil de diffusion communale.

![Taux médians enregistrés en 2025 selon la présence d'un QPV](outputs/figures/03_taux_qpv_2025.png)

## Comment reproduire

```bash
# Depuis la racine du dépôt france-open-data
uv sync --python 3.12
uv run python analyses/securite/src/ingest.py
uv run python analyses/securite/src/run_queries.py
uv run python analyses/securite/src/make_figures.py
uv run pytest -v
```

---

<a id="english-version"></a>

# Security · Recorded Crime and Territory (SSMSI)

**Question:** How is police- and gendarmerie-recorded crime (2016–2025) concentrated at the French commune level? Which indicators increased or declined over ten years, and what descriptive differences appear between communes with and without priority neighborhoods (QPV)?

> [!WARNING]
> **Mandatory methodological cautions (SSMSI):**
> 1. **Recorded ≠ actual crime:** figures measure incidents *recorded* by law enforcement (shaped by reporting propensity and policing activity).
> 2. **Statistical secrecy (`ndiff`):** out of `5,238,000` communal rows, `2,425,872` are suppressed (`est_diffuse = 'ndiff'`, NULL `nombre`). **`ndiff` is never imputed to zero.**
> 3. **Non-additive units:** the 15 indicators span 5 distinct counting units (`Infraction`, `Victime`, `Victime entendue`, `Mis en cause`, `Véhicule`) and must never be summed into a single total index.
> 4. **Housing denominator for burglaries:** `Cambriolages de logement` is measured per **1,000 dwellings** (`insee_log`), not per inhabitant.

## Findings (computed via SQL)

1. **Spatial concentration (`sql/02_concentration_communes_2025.sql`):** among diffused communes in 2025 (`est_diffuse = 'diff'`), the top **5%** of communes account for **56.6%** of *fraud/scams* (`Victime`), **58.6%** of *residential burglaries* (`Infraction`), **61.3%** of *domestic physical violence* (`Victime`), **79.2%** of *vehicle thefts* (`Véhicule`), and **88.4%** of *drug use* (`Mis en cause`).
2. **National 2016–2025 trajectories (`sql/03_evolution_nationale_2016_2025.sql`):** using the departmental table (free of communal secrecy truncation), recorded *sexual violence* (`254.5` index, `132,143` victims), *domestic physical violence* (`225.5`, `256,681` victims), and *fraud* (`178.6`, `445,463` victims) rose sharply, whereas *violent robbery without weapon* (`51.9`), *vehicle theft* (`75.7`), and *residential burglary* (`85.0`) declined.
3. **Burglaries per 1,000 dwellings (`sql/04_cambriolages_logements_2025.sql`):** across `10,664` diffused communes in 2025, rates match `insee_log` denominators; D1–D5 have a `0.00 ‰` median rate versus **12.28 ‰** dwellings in D10.
4. **QPV descriptive split (`sql/05_territoire_pauvrete_qpv_2025.sql`):** median 2025 rates among diffused communes are higher in QPV communes across all 4 selected indicators (*fraud* `6.15 ‰` vs `5.30 ‰`; *burglaries* `5.32 ‰` vs `0.00 ‰`; *domestic violence* `4.58 ‰` vs `0.00 ‰`; *vehicle theft* `1.96 ‰` vs `0.00 ‰`). Purely descriptive, no causal inference.

## How to reproduce

```bash
uv sync --python 3.12
uv run python analyses/securite/src/ingest.py
uv run python analyses/securite/src/run_queries.py
uv run python analyses/securite/src/make_figures.py
uv run pytest -v
```

## Retours & améliorations / Feedback & improvements

Vos remarques méthodologiques, suggestions SQL ou corrections sont les bienvenues via une [Issue GitHub](https://github.com/CynarJulep/france-open-data/issues) ou une Pull Request. / Methodological feedback, SQL suggestions, and pull requests are welcome via [GitHub Issues](https://github.com/CynarJulep/france-open-data/issues).

---

## Licences

- **Code:** MIT License (© 2026 CynarJulep).
- **Données / Data:** Ministère de l'Intérieur (SSMSI), INSEE (COG, Filosofi), ANCT (QPV) — *Licence Ouverte / Open Licence v2.0*.
