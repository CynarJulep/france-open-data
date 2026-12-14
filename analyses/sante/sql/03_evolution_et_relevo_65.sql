-- sql/03_evolution_et_relevo_65.sql
-- Propósito: evolución nacional ponderada 2022–2024 (LAG interanual) y caída demográfica
--            al restringir a médicos <= 65 años y <= 60 años.
-- Fuente: apl_mg (DREES).
-- Ponderación: población estandarizada (según nota metodológica DREES).
-- Unidad: millésime (agregado Francia excepto Mayotte).

WITH annual AS (
    SELECT
        millesime,
        COUNT(*) AS n_communes,
        ROUND(SUM(apl_mg * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 3) AS apl_total_pondere,
        ROUND(SUM(apl_mg_65_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 3) AS apl_65_pondere,
        ROUND(SUM(apl_mg_62_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 3) AS apl_62_pondere,
        ROUND(SUM(apl_mg_60_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 3) AS apl_60_pondere
    FROM apl_mg
    WHERE apl_mg IS NOT NULL
      AND pop_standardisee IS NOT NULL
    GROUP BY millesime
)
SELECT
    millesime,
    n_communes,
    apl_total_pondere,
    ROUND(apl_total_pondere - LAG(apl_total_pondere) OVER (ORDER BY millesime), 3) AS delta_vs_annee_prec,
    apl_65_pondere,
    ROUND((apl_65_pondere - apl_total_pondere) * 100.0 / NULLIF(apl_total_pondere, 0), 1) AS pct_drop_if_gt_65_retire,
    apl_62_pondere,
    apl_60_pondere,
    ROUND((apl_60_pondere - apl_total_pondere) * 100.0 / NULLIF(apl_total_pondere, 0), 1) AS pct_drop_if_gt_60_retire
FROM annual
ORDER BY millesime;
