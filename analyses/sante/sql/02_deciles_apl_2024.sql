-- sql/02_deciles_apl_2024.sql
-- Propósito: distribución por deciles de APL 2024 (sin umbral arbitrario de « désert médical »).
-- Fuente: apl_mg (DREES).
-- Filtros: millesime = 2024, apl_mg IS NOT NULL.
-- Unidad: decil de communes (con población total no estandarizada y APL ponderado por población estandarizada).

WITH deciles AS (
    SELECT
        code_commune,
        commune,
        apl_mg,
        apl_mg_65_ou_moins,
        apl_mg_60_ou_moins,
        pop_standardisee,
        pop_totale,
        NTILE(10) OVER (ORDER BY apl_mg) AS decil_apl
    FROM apl_mg
    WHERE millesime = 2024
      AND apl_mg IS NOT NULL
)
SELECT
    decil_apl,
    COUNT(*) AS n_communes,
    ROUND(MIN(apl_mg), 2) AS apl_min,
    ROUND(MAX(apl_mg), 2) AS apl_max,
    ROUND(MEDIAN(apl_mg), 2) AS apl_median,
    ROUND(SUM(apl_mg * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_pondere,
    ROUND(SUM(apl_mg_65_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_65_pondere,
    ROUND(SUM(pop_totale) / 1e6, 2) AS pop_totale_millions
FROM deciles
GROUP BY decil_apl
ORDER BY decil_apl;
