-- sql/04_cambriolages_logements_2025.sql
-- Propósito: deciles de tasa de cambriolages de logement en 2025 (por 1 000 logements INSEE).
-- Fuente: ssmsi_com (SSMSI).
-- Filtros: annee = 2025, est_diffuse = 'diff', indicateur = 'Cambriolages de logement'.
-- Denominador oficial: 1 000 logements (insee_log), nunca habitantes.

WITH cambriolages AS (
    SELECT
        codgeo_2026,
        nombre,
        insee_log,
        taux_pour_mille AS taux_par_1000_logements,
        ROUND(nombre * 1000.0 / NULLIF(insee_log, 0), 3) AS taux_recalcule_log,
        NTILE(10) OVER (ORDER BY taux_pour_mille) AS decil_taux
    FROM ssmsi_com
    WHERE annee = 2025
      AND est_diffuse = 'diff'
      AND indicateur = 'Cambriolages de logement'
      AND taux_pour_mille IS NOT NULL
      AND insee_log > 0
)
SELECT
    decil_taux,
    COUNT(*) AS n_communes_diff,
    ROUND(MIN(taux_par_1000_logements), 2) AS taux_min,
    ROUND(MAX(taux_par_1000_logements), 2) AS taux_max,
    ROUND(MEDIAN(taux_par_1000_logements), 2) AS taux_median,
    ROUND(SUM(nombre) * 1000.0 / NULLIF(SUM(insee_log), 0), 2) AS taux_agg_par_1000_log,
    ROUND(MAX(ABS(taux_par_1000_logements - taux_recalcule_log)), 4) AS max_diff_vs_insee_log
FROM cambriolages
GROUP BY decil_taux
ORDER BY decil_taux;
