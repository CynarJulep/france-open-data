-- sql/07_concentration_decile_inferieur.sql
-- Propósito: proporción de collèges en el decil inferior nacional de IPS (D1) según presencia de QPV
--            en la commune (2024-2025).
-- Fuentes: ips_colleges (DEPP), qpv_commune (ANCT).
-- Unidad: commune con/sin QPV (flag communal, no porcentaje de alumnos en QPV).

WITH qpv_com AS (
    SELECT DISTINCT com
    FROM qpv_commune
),
deciles AS (
    SELECT
        i.uai,
        i.secteur,
        i.ips,
        CASE WHEN q.com IS NOT NULL THEN 1 ELSE 0 END AS flag_qpv,
        NTILE(10) OVER (ORDER BY i.ips) AS decil_nacional
    FROM ips_colleges AS i
    LEFT JOIN qpv_com AS q
      ON i.code_commune = q.com
    WHERE i.annee_scolaire = '2024-2025'
      AND i.ips IS NOT NULL
)
SELECT
    flag_qpv,
    COUNT(*) AS n_colleges,
    COUNT(*) FILTER (WHERE decil_nacional = 1) AS n_in_d1,
    ROUND(COUNT(*) FILTER (WHERE decil_nacional = 1) * 100.0 / COUNT(*), 1) AS pct_in_d1,
    ROUND(AVG(ips), 2) AS ips_mean,
    ROUND(MEDIAN(ips), 2) AS ips_median
FROM deciles
GROUP BY flag_qpv
ORDER BY flag_qpv;
