-- sql/01_qa_couverture.sql
-- Propósito: controles de calidad, recuentos por millésime y cobertura geográfica
--            (COG 2026 COM+ARM y Filosofi 2021).
-- Fuentes: apl_mg (DREES), cog_commune (INSEE), filosofi (INSEE).
-- Campo: Francia excepto Mayotte (y Filosofi excluye Guadalupe 971, Guayana 973, Mayotte 976).
-- Unidad: commune / arrondissement municipal (código INSEE 5 caracteres).

WITH apl_2024 AS (
    SELECT *
    FROM apl_mg
    WHERE millesime = 2024
),
cog_valid AS (
    SELECT DISTINCT com, dep, typecom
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
    (SELECT COUNT(*) FROM apl_mg) AS total_rows_2022_2024,
    (SELECT COUNT(*) FROM apl_mg WHERE millesime = 2022) AS rows_2022,
    (SELECT COUNT(*) FROM apl_mg WHERE millesime = 2023) AS rows_2023,
    (SELECT COUNT(*) FROM apl_2024) AS rows_2024,
    (SELECT COUNT(*) FROM apl_2024 WHERE apl_mg IS NULL) AS null_apl_2024,
    (SELECT COUNT(*) FROM apl_2024 WHERE pop_standardisee IS NULL) AS null_pop_std_2024,
    (SELECT COUNT(*) FROM apl_2024 a LEFT JOIN cog_valid c ON a.code_commune = c.com WHERE c.com IS NULL) AS apl_2024_not_in_cog_com_arm,
    (SELECT COUNT(*) FROM apl_2024 a LEFT JOIN filo_com f ON a.code_commune = f.geo WHERE f.geo IS NULL) AS apl_2024_without_filosofi_pov_f;
