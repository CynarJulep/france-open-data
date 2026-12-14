-- sql/05_apl_pauvrete_qpv.sql
-- Propósito: cruce descriptivo de APL 2024 con cuartiles de pobreza communal (Filosofi 2021)
--            y presencia de QPV en la commune.
-- Fuentes: apl_mg (DREES), filosofi (GEO_OBJECT='COM', CONF_STATUS='F'), qpv_commune (ANCT).
-- Límites: Filosofi 2021 excluye Guadalupe (971), Guayana (973) y Mayotte (976); CONF_STATUS='C' excluido.
--          Sin inferencia causal.
-- Unidad: grupos territoriales (quartiles de pobreza y flag_qpv).

WITH qpv_com AS (
    SELECT DISTINCT com
    FROM qpv_commune
),
filo_pov AS (
    SELECT
        geo AS com,
        obs_value AS taux_pauvrete_60
    FROM filosofi
    WHERE geo_object = 'COM'
      AND filosofi_measure = 'PR_MD60'
      AND conf_status = 'F'
      AND obs_value IS NOT NULL
),
base AS (
    SELECT
        a.code_commune,
        a.apl_mg,
        a.apl_mg_65_ou_moins,
        a.pop_standardisee,
        CASE WHEN q.com IS NOT NULL THEN 1 ELSE 0 END AS flag_qpv,
        fp.taux_pauvrete_60,
        CASE
            WHEN fp.taux_pauvrete_60 IS NOT NULL
            THEN NTILE(4) OVER (
                PARTITION BY CASE WHEN fp.taux_pauvrete_60 IS NOT NULL THEN 1 ELSE 0 END
                ORDER BY fp.taux_pauvrete_60
            )
            ELSE NULL
        END AS quartile_pauvrete
    FROM apl_mg AS a
    LEFT JOIN qpv_com AS q
      ON a.code_commune = q.com
    LEFT JOIN filo_pov AS fp
      ON a.code_commune = fp.com
    WHERE a.millesime = 2024
      AND a.apl_mg IS NOT NULL
      AND a.pop_standardisee IS NOT NULL
)
SELECT
    flag_qpv,
    quartile_pauvrete,
    COUNT(*) AS n_communes,
    ROUND(AVG(taux_pauvrete_60), 2) AS taux_pauvrete_mean,
    ROUND(SUM(apl_mg * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_total_pondere,
    ROUND(SUM(apl_mg_65_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2) AS apl_65_pondere,
    ROUND(MEDIAN(apl_mg), 2) AS apl_median
FROM base
GROUP BY flag_qpv, quartile_pauvrete
ORDER BY flag_qpv, quartile_pauvrete NULLS LAST;
