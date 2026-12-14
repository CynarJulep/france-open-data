"""Export methodologically strict per-department commune JSONs for static web apps."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import duckdb

ROOT_DIR = Path(__file__).resolve().parents[1]
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"
EDU_PROCESSED = ROOT_DIR / "analyses" / "education" / "data" / "processed"
SANTE_PROCESSED = ROOT_DIR / "analyses" / "sante" / "data" / "processed"
SEC_PROCESSED = ROOT_DIR / "analyses" / "securite" / "data" / "processed"
DEFAULT_OUT_DIR = ROOT_DIR / "outputs" / "web"


def _round_opt(val: float | None, digits: int = 2) -> float | None:
    return round(float(val), digits) if val is not None else None


def _connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    views = {
        "cog_commune": CORE_PROCESSED / "cog_commune.parquet",
        "filosofi": CORE_PROCESSED / "filosofi.parquet",
        "qpv_commune": CORE_PROCESSED / "qpv_commune.parquet",
        "ips_colleges": EDU_PROCESSED / "ips_colleges.parquet",
        "ivac": EDU_PROCESSED / "ivac.parquet",
        "apl_mg": SANTE_PROCESSED / "apl_mg.parquet",
        "ssmsi_com": SEC_PROCESSED / "ssmsi_com.parquet",
    }
    for name, path in views.items():
        if not path.exists():
            raise FileNotFoundError(f"Missing processed Parquet file: {path}")
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    return con


def export_communes(out_dir: Path = DEFAULT_OUT_DIR) -> dict[str, Any]:
    """Build meta.json, search_index.json, and deps/{dep}.json from processed Parquet tables."""
    con = _connect()
    try:
        # 1. Base communes (COM + ARM) with QPV counts, Filosofi (COM/ARM, CONF_STATUS='F' only), and population
        base_rows = con.sql(
            """
            WITH qpv_agg AS (
                SELECT com, COUNT(*) AS qpv_count
                FROM qpv_commune
                GROUP BY com
            ),
            filo_med AS (
                SELECT geo, geo_object, obs_value, conf_status
                FROM filosofi
                WHERE geo_object IN ('COM', 'ARM')
                  AND filosofi_measure = 'MED_SL'
            ),
            filo_pov AS (
                SELECT geo, geo_object, obs_value, conf_status
                FROM filosofi
                WHERE geo_object IN ('COM', 'ARM')
                  AND filosofi_measure = 'PR_MD60'
            ),
            pop_ssmsi AS (
                SELECT DISTINCT codgeo_2026 AS com, insee_pop
                FROM ssmsi_com
                WHERE annee = 2025 AND insee_pop IS NOT NULL
            ),
            pop_apl AS (
                SELECT code_commune AS com, CAST(ROUND(pop_totale) AS BIGINT) AS pop_totale
                FROM apl_mg
                WHERE millesime = 2024 AND pop_totale IS NOT NULL
            )
            SELECT
                c.com,
                c.libelle,
                c.dep,
                c.reg,
                c.typecom,
                COALESCE(pa.pop_totale, ps.insee_pop) AS pop,
                COALESCE(q.qpv_count, 0) AS qpv_count,
                CASE WHEN fm.conf_status = 'F' THEN fm.obs_value ELSE NULL END AS niveau_vie_median,
                CASE WHEN fp.conf_status = 'F' THEN fp.obs_value ELSE NULL END AS taux_pauvrete_60,
                CASE
                    WHEN fm.conf_status = 'C' OR fp.conf_status = 'C' THEN TRUE
                    ELSE FALSE
                END AS filosofi_secret
            FROM cog_commune c
            LEFT JOIN qpv_agg q ON q.com = c.com
            LEFT JOIN filo_med fm ON fm.geo = c.com AND fm.geo_object = c.typecom
            LEFT JOIN filo_pov fp ON fp.geo = c.com AND fp.geo_object = c.typecom
            LEFT JOIN pop_apl pa ON pa.com = c.com
            LEFT JOIN pop_ssmsi ps ON ps.com = c.com
            WHERE c.typecom IN ('COM', 'ARM')
            ORDER BY COALESCE(pa.pop_totale, ps.insee_pop) DESC NULLS LAST, c.libelle ASC
            """
        ).fetchall()

        # 2. Education (IPS 2024-2025 + IVAC 2025)
        edu_rows = con.sql(
            """
            SELECT
                i.code_commune,
                i.uai,
                i.nom_etablissement,
                i.secteur,
                i.ips,
                v.taux_reussite_g,
                v.va_taux_reussite_g
            FROM ips_colleges i
            LEFT JOIN ivac v ON i.uai = v.uai AND v.session = 2025
            WHERE i.annee_scolaire = '2024-2025'
            ORDER BY i.code_commune, i.ips DESC NULLS LAST, i.nom_etablissement
            """
        ).fetchall()

        edu_by_com: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for com, uai, nom, secteur, ips, taux_r, va_r in edu_rows:
            edu_by_com[com].append(
                {
                    "uai": uai,
                    "nom": nom,
                    "secteur": "public" if secteur == "public" else "privé",
                    "ips": _round_opt(ips, 1),
                    "taux_reussite_g": _round_opt(taux_r, 1),
                    "va_taux_reussite_g": _round_opt(va_r, 1),
                }
            )

        # 3. Healthcare (DREES APL 2022 & 2024 with national 2024 decile)
        sante_rows = con.sql(
            """
            WITH apl_24 AS (
                SELECT
                    code_commune,
                    apl_mg,
                    apl_mg_65_ou_moins,
                    apl_mg_60_ou_moins,
                    NTILE(10) OVER (ORDER BY apl_mg) AS decile_2024
                FROM apl_mg
                WHERE millesime = 2024 AND apl_mg IS NOT NULL
            ),
            apl_22 AS (
                SELECT code_commune, apl_mg AS apl_2022
                FROM apl_mg
                WHERE millesime = 2022 AND apl_mg IS NOT NULL
            )
            SELECT
                a24.code_commune,
                a24.apl_mg,
                a24.apl_mg_65_ou_moins,
                a24.apl_mg_60_ou_moins,
                a22.apl_2022,
                a24.decile_2024
            FROM apl_24 a24
            LEFT JOIN apl_22 a22 ON a22.code_commune = a24.code_commune
            """
        ).fetchall()

        sante_by_com: dict[str, dict[str, Any]] = {}
        for com, apl24, apl65, apl60, apl22, dec24 in sante_rows:
            delta = round(apl24 - apl22, 2) if (apl24 is not None and apl22 is not None) else None
            pct_drop_65 = (
                round((apl65 - apl24) * 100.0 / apl24, 1)
                if (apl24 and apl65 is not None)
                else None
            )
            sante_by_com[com] = {
                "apl_2024": _round_opt(apl24, 2),
                "apl_65": _round_opt(apl65, 2),
                "apl_60": _round_opt(apl60, 2),
                "apl_2022": _round_opt(apl22, 2),
                "delta_2022_2024": delta,
                "pct_drop_65": pct_drop_65,
                "decile_2024": int(dec24),
            }

        # 4. Security (SSMSI 2025: diffused indicators + suppressed count, NEVER impute ndiff)
        sec_counts_rows = con.sql(
            """
            SELECT
                codgeo_2026,
                COUNT(*) FILTER (WHERE est_diffuse = 'diff') AS diffused_count,
                COUNT(*) FILTER (WHERE est_diffuse = 'ndiff') AS suppressed_count
            FROM ssmsi_com
            WHERE annee = 2025
            GROUP BY codgeo_2026
            """
        ).fetchall()
        sec_counts = {com: (int(d), int(s)) for com, d, s in sec_counts_rows}

        sec_diff_rows = con.sql(
            """
            SELECT
                codgeo_2026,
                indicateur,
                unite_de_compte,
                CAST(nombre AS BIGINT) AS nombre,
                taux_pour_mille
            FROM ssmsi_com
            WHERE annee = 2025
              AND est_diffuse = 'diff'
              AND nombre IS NOT NULL
            ORDER BY codgeo_2026, nombre DESC, indicateur
            """
        ).fetchall()

        sec_inds_by_com: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for com, ind, unit, nombre, taux in sec_diff_rows:
            denom = "1 000 logements" if ind == "Cambriolages de logement" else "1 000 hab."
            sec_inds_by_com[com].append(
                {
                    "nom": ind,
                    "unite": unit,
                    "nombre": int(nombre),
                    "taux_pour_mille": _round_opt(taux, 2),
                    "denominateur": denom,
                }
            )

        # 5. National benchmarks for meta.json
        nat_ips = con.sql(
            """
            SELECT ROUND(AVG(ips), 2)
            FROM ips_colleges
            WHERE annee_scolaire = '2024-2025' AND ips IS NOT NULL
            """
        ).fetchall()[0][0]
        nat_apl24, nat_apl65 = con.sql(
            """
            SELECT
                ROUND(SUM(apl_mg * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2),
                ROUND(SUM(apl_mg_65_ou_moins * pop_standardisee) / NULLIF(SUM(pop_standardisee), 0), 2)
            FROM apl_mg
            WHERE millesime = 2024 AND apl_mg IS NOT NULL AND pop_standardisee IS NOT NULL
            """
        ).fetchall()[0]
    finally:
        con.close()

    # Assemble department payloads & search index
    deps_payload: dict[str, dict[str, Any]] = defaultdict(dict)
    search_index: list[list[Any]] = []

    for com, nom, dep, reg, typecom, pop, qpv_count, med_sl, pov_60, filo_secret in base_rows:
        search_index.append([com, nom, dep, int(pop) if pop is not None else None])

        colleges = edu_by_com.get(com)
        if colleges:
            ips_vals = [c["ips"] for c in colleges if c["ips"] is not None]
            pub_vals = [c["ips"] for c in colleges if c["secteur"] == "public" and c["ips"] is not None]
            priv_vals = [c["ips"] for c in colleges if c["secteur"] != "public" and c["ips"] is not None]
            va_vals = [c["va_taux_reussite_g"] for c in colleges if c["va_taux_reussite_g"] is not None]
            edu_block: dict[str, Any] | None = {
                "n_colleges": len(colleges),
                "n_public": sum(1 for c in colleges if c["secteur"] == "public"),
                "n_prive": sum(1 for c in colleges if c["secteur"] != "public"),
                "ips_mean": round(sum(ips_vals) / len(ips_vals), 1) if ips_vals else None,
                "ips_public": round(sum(pub_vals) / len(pub_vals), 1) if pub_vals else None,
                "ips_prive": round(sum(priv_vals) / len(priv_vals), 1) if priv_vals else None,
                "va_dnb_mean": round(sum(va_vals) / len(va_vals), 1) if va_vals else None,
                "colleges": colleges,
            }
        else:
            edu_block = None

        if com in sec_counts:
            diff_c, supp_c = sec_counts[com]
            sec_block: dict[str, Any] | None = {
                "annee": 2025,
                "diffused_count": diff_c,
                "suppressed_count": supp_c,
                "indicateurs": sec_inds_by_com.get(com, []),
            }
        else:
            sec_block = None

        deps_payload[dep][com] = {
            "code": com,
            "nom": nom,
            "dep": dep,
            "reg": reg,
            "typecom": typecom,
            "territoire": {
                "pop": int(pop) if pop is not None else None,
                "qpv": qpv_count > 0,
                "qpv_count": int(qpv_count),
                "niveau_vie_median": _round_opt(med_sl, 0),
                "taux_pauvrete_60": _round_opt(pov_60, 1),
                "filosofi_secret": bool(filo_secret),
            },
            "education": edu_block,
            "sante": sante_by_com.get(com),
            "securite": sec_block,
        }

    deps_dir = out_dir / "deps"
    deps_dir.mkdir(parents=True, exist_ok=True)

    for dep, payload in deps_payload.items():
        (deps_dir / f"{dep}.json").write_text(
            json.dumps(payload, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )

    (out_dir / "search_index.json").write_text(
        json.dumps(search_index, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )

    meta = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_communes": len(search_index),
        "total_departments": len(deps_payload),
        "national_benchmarks": {
            "ips_mean_2024_2025": float(nat_ips),
            "apl_total_2024": float(nat_apl24),
            "apl_65_2024": float(nat_apl65),
        },
        "sources": {
            "cog": "INSEE COG 2026 (Licence Ouverte v2.0)",
            "filosofi": "INSEE Filosofi 2021, géo 2025 (Licence Ouverte v2.0, hors 971/973/976)",
            "qpv": "ANCT QPV 2024, COG 2025 (Licence Ouverte v2.0)",
            "education": "DEPP IPS 2024-2025 & IVAC 2025 (Licence Ouverte v2.0)",
            "sante": "DREES APL médecins généralistes 2022–2024 (Licence Ouverte v2.0, hors Mayotte)",
            "securite": "Ministère de l'Intérieur SSMSI 2025, géo 2026 (Licence Ouverte v2.0)",
        },
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Export per-department commune JSON files.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Destination directory for meta.json, search_index.json, and deps/*.json",
    )
    args = parser.parse_args()
    meta = export_communes(args.out_dir)

    total_bytes = sum(p.stat().st_size for p in args.out_dir.rglob("*.json"))
    idx_bytes = (args.out_dir / "search_index.json").stat().st_size
    print(
        f"Exported {meta['total_communes']} communes across {meta['total_departments']} departments "
        f"({total_bytes / (1024 * 1024):.2f} MB total, search_index.json: {idx_bytes / 1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
