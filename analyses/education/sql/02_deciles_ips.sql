-- sql/02_deciles_ips.sql
-- Propósito: deciles nacionales y académicos de IPS y percentil nacional en la rentrée 2024-2025.
-- Fuente: ips_colleges (DEPP).
-- Filtros: annee_scolaire = '2024-2025', ips IS NOT NULL (no imputar IPS faltantes).
-- Unidad: établissement (UAI).

WITH ips_2024_2025 AS (
    SELECT
        uai,
        nom_etablissement,
        academie,
        secteur,
        code_commune,
        ips
    FROM ips_colleges
    WHERE annee_scolaire = '2024-2025'
      AND ips IS NOT NULL
)
SELECT
    uai,
    nom_etablissement,
    academie,
    secteur,
    code_commune,
    ips,
    NTILE(10) OVER (ORDER BY ips) AS decil_nacional,
    NTILE(10) OVER (PARTITION BY academie ORDER BY ips) AS decil_academie,
    ROUND(PERCENT_RANK() OVER (ORDER BY ips), 4) AS percentil_nacional,
    ROUND(AVG(ips) OVER (PARTITION BY academie, secteur), 2) AS ips_medio_academie_secteur
FROM ips_2024_2025;
