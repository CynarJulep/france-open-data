-- sql/01_qa_couverture.sql
-- Propósito: controles de calidad, secreto estadístico (diff vs ndiff), unidades de cuenta
--            y cobertura geográfica contra COG 2026 (COM+ARM) y Filosofi 2021 (geo 2025).
-- Fuentes: ssmsi_com, ssmsi_dep, cog_commune, filosofi.
-- Regla: ndiff jamás se imputa como 0.

WITH com_2025 AS (
    SELECT DISTINCT codgeo_2026
    FROM ssmsi_com
    WHERE annee = 2025
),
cog_valid AS (
    SELECT DISTINCT com
    FROM cog_commune
    WHERE typecom IN ('COM', 'ARM')
),
filo_com AS (
    SELECT DISTINCT geo
    FROM filosofi
    WHERE geo_object = 'COM'
      AND filosofi_measure = 'PR_MD60'
      AND conf_status = 'F'
      AND obs_value IS NOT NULL
)
SELECT
    (SELECT COUNT(*) FROM ssmsi_com) AS total_com_rows,
    (SELECT COUNT(*) FROM ssmsi_com WHERE est_diffuse = 'diff') AS rows_diff,
    (SELECT COUNT(*) FROM ssmsi_com WHERE est_diffuse = 'ndiff') AS rows_ndiff,
    (SELECT COUNT(*) FROM ssmsi_com WHERE est_diffuse = 'ndiff' AND nombre IS NOT NULL) AS ndiff_non_null_nombre,
    (SELECT COUNT(DISTINCT indicateur) FROM ssmsi_com) AS n_indicateurs_com,
    (SELECT COUNT(DISTINCT unite_de_compte) FROM ssmsi_com) AS n_unites_compte_com,
    (SELECT MIN(annee) FROM ssmsi_com) AS annee_min,
    (SELECT MAX(annee) FROM ssmsi_com) AS annee_max,
    (SELECT COUNT(*) FROM ssmsi_dep) AS total_dep_rows,
    (SELECT COUNT(*) FROM com_2025) AS n_communes_ssmsi_2025,
    (SELECT COUNT(*) FROM com_2025 s LEFT JOIN cog_valid c ON s.codgeo_2026 = c.com WHERE c.com IS NULL) AS ssmsi_2025_not_in_cog_com_arm,
    (SELECT COUNT(*) FROM com_2025 s LEFT JOIN filo_com f ON s.codgeo_2026 = f.geo WHERE f.geo IS NULL) AS ssmsi_2025_without_filosofi_pov_f;
