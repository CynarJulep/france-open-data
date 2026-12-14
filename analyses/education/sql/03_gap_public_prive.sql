-- sql/03_gap_public_prive.sql
-- Propósito: comparación descriptiva de IPS entre sector público y privado bajo contrato por academia.
-- Fuente: ips_colleges (DEPP).
-- Filtros: annee_scolaire = '2024-2025', ips IS NOT NULL.
-- Unidad: académie (agregación de establecimientos). Sin inferencia causal.

WITH base AS (
    SELECT
        academie,
        secteur,
        ips
    FROM ips_colleges
    WHERE annee_scolaire = '2024-2025'
      AND ips IS NOT NULL
),
by_sector AS (
    SELECT
        academie,
        COUNT(*) FILTER (WHERE secteur = 'public') AS n_public,
        COUNT(*) FILTER (WHERE secteur != 'public') AS n_prive,
        ROUND(AVG(ips) FILTER (WHERE secteur = 'public'), 2) AS ips_mean_public,
        ROUND(AVG(ips) FILTER (WHERE secteur != 'public'), 2) AS ips_mean_prive,
        ROUND(MEDIAN(ips) FILTER (WHERE secteur = 'public'), 2) AS ips_median_public,
        ROUND(MEDIAN(ips) FILTER (WHERE secteur != 'public'), 2) AS ips_median_prive,
        ROUND(
            QUANTILE_CONT(ips, 0.90) - QUANTILE_CONT(ips, 0.10),
            2
        ) AS spread_p90_p10_all
    FROM base
    GROUP BY academie
)
SELECT
    academie,
    n_public,
    n_prive,
    ips_mean_public,
    ips_mean_prive,
    ROUND(ips_mean_prive - ips_mean_public, 2) AS gap_prive_minus_public,
    ips_median_public,
    ips_median_prive,
    spread_p90_p10_all,
    ROUND(AVG(ips_mean_prive - ips_mean_public) OVER (), 2) AS mean_gap_across_academies
FROM by_sector
WHERE n_public > 0 AND n_prive > 0
ORDER BY gap_prive_minus_public DESC;
