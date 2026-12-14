-- sql/04_ranking_departemental_pondere.sql
-- Propósito: ranking departamental de APL 2024 ponderado por población estandarizada,
--            comparando todos los médicos generalistas vs <= 65 años.
-- Fuentes: apl_mg (DREES), cog_commune (INSEE, TYPECOM IN ('COM', 'ARM')).
-- Campo: Francia excepto Mayotte (976).
-- Unidad: département (código INSEE `dep`).

WITH joined AS (
    SELECT
        c.dep,
        a.apl_mg,
        a.apl_mg_65_ou_moins,
        a.apl_mg_60_ou_moins,
        a.pop_standardisee,
        a.pop_totale
    FROM apl_mg AS a
    JOIN cog_commune AS c
      ON c.com = a.code_commune
     AND c.typecom IN ('COM', 'ARM')
    WHERE a.millesime = 2024
      AND a.apl_mg IS NOT NULL
      AND a.pop_standardisee IS NOT NULL
)
SELECT
    dep,
    COUNT(*) AS n_unites_cog,
    ROUND(SUM(pop_totale) / 1e3, 1) AS pop_totale_k,
    ROUND(SUM(apl_mg * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_total_pondere,
    ROUND(SUM(apl_mg_65_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_65_pondere,
    ROUND(SUM(apl_mg_60_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_60_pondere,
    ROUND(
        (SUM(apl_mg_65_ou_moins * pop_standardisee) - SUM(apl_mg * pop_standardisee))
        * 100.0 / NULLIF(SUM(apl_mg * pop_standardisee), 0),
        1
    ) AS pct_drop_65
FROM joined
GROUP BY dep
ORDER BY apl_total_pondere ASC;
