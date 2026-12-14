-- sql/05_territorio_filosofi_qpv.sql
-- Propósito: describir el IPS (2024-2025) y la VA DNB (2025) según presencia de QPV en la commune
--            y cuartiles de tasa de pobreza communal (Filosofi 2021).
-- Fuentes: ips_colleges, ivac, filosofi (GEO_OBJECT='COM', CONF_STATUS='F'), qpv_commune.
-- Límites: flag_qpv indica al menos un QPV en la commune (no % de alumnos en QPV).
--          Filosofi 2021 excluye Guadalupe (971), Guayana (973) y Mayotte (976); CONF_STATUS='C' se excluye.
-- Unidad: establecimiento (UAI) agrupado por condición territorial.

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
        i.uai,
        i.code_commune,
        i.code_dep,
        i.ips,
        v.va_taux_reussite_g,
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
    FROM ips_colleges AS i
    LEFT JOIN ivac AS v
      ON i.uai = v.uai
     AND v.session = 2025
    LEFT JOIN qpv_com AS q
      ON i.code_commune = q.com
    LEFT JOIN filo_pov AS fp
      ON i.code_commune = fp.com
    WHERE i.annee_scolaire = '2024-2025'
      AND i.ips IS NOT NULL
)
SELECT
    flag_qpv,
    quartile_pauvrete,
    COUNT(*) AS n_colleges,
    ROUND(AVG(ips), 2) AS ips_mean,
    ROUND(MEDIAN(ips), 2) AS ips_median,
    ROUND(AVG(taux_pauvrete_60), 2) AS taux_pauvrete_mean,
    ROUND(AVG(va_taux_reussite_g), 2) AS va_taux_reussite_mean
FROM base
GROUP BY flag_qpv, quartile_pauvrete
ORDER BY flag_qpv, quartile_pauvrete NULLS LAST;
