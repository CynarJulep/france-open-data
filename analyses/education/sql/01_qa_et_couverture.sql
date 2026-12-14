-- sql/01_qa_et_couverture.sql
-- Propósito: controles de calidad, recuentos por año/sesión, valores nulos y tasas de match
--            (join UAI IPS 2024-2025 <-> IVAC 2025, COG 2026 y Filosofi 2021 geo 2025).
-- Fuentes: ips_colleges, ivac, cog_commune (TYPECOM='COM'), filosofi (GEO_OBJECT='COM').
-- Unidad: establecimiento (UAI) y commune (código INSEE 5 caracteres).

WITH ips_2425 AS (
    SELECT *
    FROM ips_colleges
    WHERE annee_scolaire = '2024-2025'
),
ivac_2025 AS (
    SELECT *
    FROM ivac
    WHERE session = 2025
),
filo_com AS (
    SELECT DISTINCT geo
    FROM filosofi
    WHERE geo_object = 'COM'
      AND filosofi_measure = 'PR_MD60'
      AND conf_status = 'F'
),
cog_com AS (
    SELECT DISTINCT com
    FROM cog_commune
    WHERE typecom = 'COM'
),
cog_com_arm AS (
    SELECT DISTINCT com
    FROM cog_commune
    WHERE typecom IN ('COM', 'ARM')
)
SELECT
    (SELECT COUNT(*) FROM ips_colleges) AS total_ips_rows,
    (SELECT COUNT(*) FROM ips_colleges WHERE ips IS NULL) AS total_ips_null,
    (SELECT COUNT(*) FROM ips_2425) AS ips_2024_2025_rows,
    (SELECT COUNT(*) FROM ips_2425 WHERE ips IS NOT NULL) AS ips_2024_2025_non_null,
    (SELECT COUNT(*) FROM ivac) AS total_ivac_rows,
    (SELECT COUNT(*) FROM ivac_2025) AS ivac_2025_rows,
    (SELECT COUNT(*) FROM ips_2425 i JOIN ivac_2025 v ON i.uai = v.uai) AS uai_matched_2024_2025,
    (SELECT COUNT(*) FROM ips_2425 i LEFT JOIN ivac_2025 v ON i.uai = v.uai WHERE v.uai IS NULL) AS ips_without_ivac_2025,
    (SELECT COUNT(*) FROM ivac_2025 v LEFT JOIN ips_2425 i ON v.uai = i.uai WHERE i.uai IS NULL) AS ivac_without_ips_2024_2025,
    (SELECT COUNT(*) FROM ips_2425 i LEFT JOIN cog_com c ON i.code_commune = c.com WHERE c.com IS NULL) AS ips_commune_not_in_cog_com,
    (SELECT COUNT(*) FROM ips_2425 i LEFT JOIN cog_com_arm ca ON i.code_commune = ca.com WHERE ca.com IS NULL) AS ips_commune_not_in_cog_com_or_arm,
    (SELECT COUNT(*) FROM ips_2425 i LEFT JOIN filo_com f ON i.code_commune = f.geo WHERE f.geo IS NULL) AS ips_without_filosofi_pov_f;
