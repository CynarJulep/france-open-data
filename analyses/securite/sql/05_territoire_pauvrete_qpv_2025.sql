-- sql/05_territoire_pauvrete_qpv_2025.sql
-- Propósito: comparación descriptiva de tasas registradas en 2025 (est_diffuse = 'diff') según
--            presencia de QPV en la commune, para 4 indicadores de distinta naturaleza y unidad.
-- Fuentes: ssmsi_com (SSMSI 2025, géo 2026), qpv_commune (ANCT, géo 2025), filosofi (2021, géo 2025).
-- Límites: relación puramente descriptiva (sin causalidad). Délinquance enregistrée != réelle.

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
selected AS (
    SELECT
        s.indicateur,
        s.unite_de_compte,
        s.codgeo_2026,
        s.taux_pour_mille,
        CASE WHEN q.com IS NOT NULL THEN 1 ELSE 0 END AS flag_qpv,
        fp.taux_pauvrete_60
    FROM ssmsi_com AS s
    LEFT JOIN qpv_com AS q
      ON s.codgeo_2026 = q.com
    LEFT JOIN filo_pov AS fp
      ON s.codgeo_2026 = fp.com
    WHERE s.annee = 2025
      AND s.est_diffuse = 'diff'
      AND s.taux_pour_mille IS NOT NULL
      AND s.indicateur IN (
          'Cambriolages de logement',
          'Escroqueries et fraudes aux moyens de paiement',
          'Violences physiques intrafamiliales',
          'Vols de véhicule'
      )
)
SELECT
    indicateur,
    unite_de_compte,
    flag_qpv,
    COUNT(*) AS n_communes_diff,
    ROUND(MEDIAN(taux_pour_mille), 2) AS taux_median_pour_mille,
    ROUND(QUANTILE_CONT(taux_pour_mille, 0.75) - QUANTILE_CONT(taux_pour_mille, 0.25), 2) AS iqr_taux,
    ROUND(AVG(taux_pauvrete_60), 2) AS taux_pauvrete_mean_non_conf
FROM selected
GROUP BY indicateur, unite_de_compte, flag_qpv
ORDER BY indicateur, flag_qpv;
