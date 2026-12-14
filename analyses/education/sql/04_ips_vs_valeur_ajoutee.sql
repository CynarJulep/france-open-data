-- sql/04_ips_vs_valeur_ajoutee.sql
-- Propósito: asociación descriptiva entre IPS (2024-2025) y valeur ajoutée al DNB (IVAC sesión 2025)
--            resumida por decil nacional de IPS.
-- Fuentes: ips_colleges, ivac (DEPP). Join por UAI.
-- Filtros: annee_scolaire = '2024-2025', session = 2025, ips IS NOT NULL, va_taux_reussite_g IS NOT NULL.
-- Unidad: decil nacional de IPS (calculado sobre establecimientos con ambos indicadores).

WITH matched AS (
    SELECT
        i.uai,
        i.secteur,
        i.ips,
        v.taux_reussite_g,
        v.va_taux_reussite_g,
        NTILE(10) OVER (ORDER BY i.ips) AS decil_ips
    FROM ips_colleges AS i
    JOIN ivac AS v
      ON i.uai = v.uai
    WHERE i.annee_scolaire = '2024-2025'
      AND v.session = 2025
      AND i.ips IS NOT NULL
      AND v.va_taux_reussite_g IS NOT NULL
)
SELECT
    decil_ips,
    COUNT(*) AS n_colleges,
    COUNT(*) FILTER (WHERE secteur = 'public') AS n_public,
    COUNT(*) FILTER (WHERE secteur != 'public') AS n_prive,
    ROUND(MIN(ips), 1) AS ips_min,
    ROUND(MAX(ips), 1) AS ips_max,
    ROUND(AVG(ips), 2) AS ips_mean,
    ROUND(AVG(taux_reussite_g), 2) AS taux_reussite_mean,
    ROUND(AVG(va_taux_reussite_g), 2) AS va_taux_reussite_mean,
    ROUND(MEDIAN(va_taux_reussite_g), 2) AS va_taux_reussite_median,
    ROUND(AVG(CASE WHEN va_taux_reussite_g >= 3.0 THEN 1.0 ELSE 0.0 END) * 100, 1) AS pct_va_ge_3pts
FROM matched
GROUP BY decil_ips
ORDER BY decil_ips;
