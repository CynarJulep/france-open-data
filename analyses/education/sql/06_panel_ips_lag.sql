-- sql/06_panel_ips_lag.sql
-- Propósito: variación interanual del IPS por UAI (2023-2024 a 2025-2026).
-- Fuente: ips_colleges (DEPP).
-- Regla DEPP: no sobreinterpretar diferencias de 3 puntos o menos de IPS.
-- Unidad: transición establecimiento-año (UAI, annee_scolaire).

WITH panel AS (
    SELECT
        uai,
        annee_scolaire,
        ips,
        LAG(ips) OVER (PARTITION BY uai ORDER BY annee_scolaire) AS ips_precedent
    FROM ips_colleges
    WHERE ips IS NOT NULL
),
deltas AS (
    SELECT
        uai,
        annee_scolaire,
        ips,
        ips_precedent,
        ROUND(ips - ips_precedent, 2) AS delta_ips
    FROM panel
    WHERE ips_precedent IS NOT NULL
)
SELECT
    annee_scolaire,
    COUNT(*) AS n_transitions,
    ROUND(AVG(delta_ips), 3) AS delta_mean,
    ROUND(MEDIAN(delta_ips), 2) AS delta_median,
    COUNT(*) FILTER (WHERE ABS(delta_ips) <= 3.0) AS n_stable_le_3pts,
    ROUND(COUNT(*) FILTER (WHERE ABS(delta_ips) <= 3.0) * 100.0 / COUNT(*), 1) AS pct_stable_le_3pts,
    COUNT(*) FILTER (WHERE delta_ips > 3.0) AS n_hausse_gt_3pts,
    COUNT(*) FILTER (WHERE delta_ips < -3.0) AS n_baisse_lt_minus_3pts
FROM deltas
GROUP BY annee_scolaire
ORDER BY annee_scolaire;
