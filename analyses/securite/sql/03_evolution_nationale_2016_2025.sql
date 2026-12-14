-- sql/03_evolution_nationale_2016_2025.sql
-- Propósito: series nacionales 2016–2025 desde la base departamental (sin sesgo de secreto communal),
--            con índice base 2016 = 100 y variación interanual LAG.
-- Fuente: ssmsi_dep (SSMSI).
-- Regla: separado estrictamente por indicateur y unite_de_compte.

WITH national AS (
    SELECT
        indicateur,
        unite_de_compte,
        annee,
        SUM(nombre) AS total_national
    FROM ssmsi_dep
    WHERE nombre IS NOT NULL
    GROUP BY indicateur, unite_de_compte, annee
),
with_lags AS (
    SELECT
        indicateur,
        unite_de_compte,
        annee,
        CAST(total_national AS BIGINT) AS total_national,
        FIRST_VALUE(total_national) OVER (
            PARTITION BY indicateur, unite_de_compte
            ORDER BY annee
        ) AS base_2016,
        LAG(total_national) OVER (
            PARTITION BY indicateur, unite_de_compte
            ORDER BY annee
        ) AS prev_year
    FROM national
)
SELECT
    indicateur,
    unite_de_compte,
    annee,
    total_national,
    ROUND(total_national * 100.0 / NULLIF(base_2016, 0), 1) AS index_2016_100,
    ROUND((total_national - prev_year) * 100.0 / NULLIF(prev_year, 0), 1) AS pct_vs_prev_year
FROM with_lags
ORDER BY indicateur, annee;
