-- sql/02_concentration_communes_2025.sql
-- Propósito: concentración territorial de hechos registrados en 2025 (top 1 %, 5 % y 10 %
--            de communes difundidas), estrictamente separado por indicador y unidad de cuenta.
-- Fuente: ssmsi_com (SSMSI).
-- Filtros: annee = 2025, est_diffuse = 'diff', nombre IS NOT NULL.
-- Regla: nunca sumar indicadores con distinta unite_de_compte.

WITH base AS (
    SELECT
        indicateur,
        unite_de_compte,
        codgeo_2026,
        nombre,
        SUM(nombre) OVER (PARTITION BY indicateur, unite_de_compte) AS total_faits_diff,
        ROW_NUMBER() OVER (
            PARTITION BY indicateur, unite_de_compte
            ORDER BY nombre DESC, codgeo_2026 ASC
        ) AS rang,
        COUNT(*) OVER (PARTITION BY indicateur, unite_de_compte) AS n_communes_diff
    FROM ssmsi_com
    WHERE annee = 2025
      AND est_diffuse = 'diff'
      AND nombre IS NOT NULL
)
SELECT
    indicateur,
    unite_de_compte,
    MAX(n_communes_diff) AS n_communes_diff,
    CAST(MAX(total_faits_diff) AS BIGINT) AS total_faits_diff,
    ROUND(SUM(CASE WHEN rang <= 0.01 * n_communes_diff THEN nombre ELSE 0 END) * 100.0 / NULLIF(MAX(total_faits_diff), 0), 1) AS pct_top_1pct_communes,
    ROUND(SUM(CASE WHEN rang <= 0.05 * n_communes_diff THEN nombre ELSE 0 END) * 100.0 / NULLIF(MAX(total_faits_diff), 0), 1) AS pct_top_5pct_communes,
    ROUND(SUM(CASE WHEN rang <= 0.10 * n_communes_diff THEN nombre ELSE 0 END) * 100.0 / NULLIF(MAX(total_faits_diff), 0), 1) AS pct_top_10pct_communes
FROM base
GROUP BY indicateur, unite_de_compte
ORDER BY pct_top_1pct_communes DESC;
