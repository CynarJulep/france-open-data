"""Download and normalize SSMSI communal & departmental recorded crime datasets (2016-2025)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

import polars as pl

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import referentiels  # noqa: E402
from core.download import download_file  # noqa: E402
from core.manifest import ManifestEntry, sha256_file, upsert_manifest_entry  # noqa: E402

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ANALYSIS_DIR / "data" / "raw"
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
MANIFEST_PATH = ANALYSIS_DIR / "MANIFEST.json"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"

SOURCE_PAGE = (
    "https://www.data.gouv.fr/datasets/"
    "bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-"
    "par-la-police-et-la-gendarmerie-nationales"
)

DATASETS = [
    {
        "filename": "ssmsi_communal.parquet",
        "url": "https://static.data.gouv.fr/resources/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales/20260709-120017/donnee-comm-data.gouv-parquet-2025-geographie2026-produit-le2026-06-25.parquet",
        "source_page": SOURCE_PAGE,
        "producer": "Ministère de l'Intérieur — SSMSI",
        "millesime": "2016–2025 (géographie 2026, produit le 2026-06-25)",
        "license": "Licence Ouverte v2.0 (lov2)",
        "notes": "Base communale (5,238M lignes). Règle : filtrer est_diffuse='diff' ; ne jamais imputer 0 sur ndiff.",
    },
    {
        "filename": "ssmsi_departemental.csv",
        "url": "https://static.data.gouv.fr/resources/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales/20260709-120038/donnee-dep-data.gouv-2025-geographie2026-produit-le2026-06-25.csv",
        "source_page": SOURCE_PAGE,
        "producer": "Ministère de l'Intérieur — SSMSI",
        "millesime": "2016–2025 (géographie 2026, produit le 2026-06-25)",
        "license": "Licence Ouverte v2.0 (lov2)",
        "notes": "Base départementale (inclut les indicateurs non diffusés à l'échelle communale, ex. homicides).",
    },
]


def _ensure_referentials() -> None:
    required = ["cog_commune.parquet", "filosofi.parquet", "qpv_commune.parquet"]
    if any(not (CORE_PROCESSED / name).exists() for name in required):
        referentiels.main()


def _ensure_downloaded(spec: dict[str, str], *, force: bool = False) -> Path:
    dest = RAW_DIR / spec["filename"]
    if dest.exists() and not force:
        upsert_manifest_entry(
            MANIFEST_PATH,
            ManifestEntry(
                filename=spec["filename"],
                url=spec["url"],
                final_url=spec["url"],
                source_page=spec["source_page"],
                producer=spec["producer"],
                millesime=spec["millesime"],
                license=spec["license"],
                bytes=dest.stat().st_size,
                sha256=sha256_file(dest),
                downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                notes=spec["notes"],
            ),
        )
        return dest

    final_url, size_bytes, digest = download_file(spec["url"], dest)
    upsert_manifest_entry(
        MANIFEST_PATH,
        ManifestEntry(
            filename=spec["filename"],
            url=spec["url"],
            final_url=final_url,
            source_page=spec["source_page"],
            producer=spec["producer"],
            millesime=spec["millesime"],
            license=spec["license"],
            bytes=size_bytes,
            sha256=digest,
            downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            notes=spec["notes"],
        ),
    )
    return dest


def _process_communal(raw_path: Path) -> Path:
    df = pl.read_parquet(raw_path)
    out_df = df.select(
        [
            pl.col("CODGEO_2026").cast(pl.Utf8).str.strip_chars().str.zfill(5).alias("codgeo_2026"),
            pl.col("annee").cast(pl.Int64).alias("annee"),
            pl.col("indicateur").cast(pl.Utf8).alias("indicateur"),
            pl.col("unite_de_compte").cast(pl.Utf8).alias("unite_de_compte"),
            pl.col("nombre").cast(pl.Float64).alias("nombre"),
            pl.col("taux_pour_mille").cast(pl.Float64).alias("taux_pour_mille"),
            pl.col("est_diffuse").cast(pl.Utf8).str.strip_chars().alias("est_diffuse"),
            pl.col("insee_pop").cast(pl.Int64).alias("insee_pop"),
            pl.col("insee_log").cast(pl.Int64).alias("insee_log"),
            pl.col("complement_info_nombre").cast(pl.Float64).alias("complement_info_nombre"),
            pl.col("complement_info_taux").cast(pl.Float64).alias("complement_info_taux"),
        ]
    )
    out = PROCESSED_DIR / "ssmsi_com.parquet"
    out_df.write_parquet(out)
    return out


def _process_departemental(raw_path: Path) -> Path:
    df = pl.read_csv(raw_path, separator=";", infer_schema=False, encoding="utf8")
    out_df = df.select(
        [
            pl.col("Code_departement").str.strip_chars().alias("code_departement"),
            pl.col("Code_region").str.strip_chars().alias("code_region"),
            pl.col("annee").str.strip_chars().cast(pl.Int64).alias("annee"),
            pl.col("indicateur").str.strip_chars().alias("indicateur"),
            pl.col("unite_de_compte").str.strip_chars().alias("unite_de_compte"),
            pl.col("nombre").str.strip_chars().str.replace(",", ".").cast(pl.Float64, strict=False).alias("nombre"),
            pl.col("taux_pour_mille")
            .str.strip_chars()
            .str.replace(",", ".")
            .cast(pl.Float64, strict=False)
            .alias("taux_pour_mille"),
            pl.col("insee_pop").str.strip_chars().cast(pl.Int64, strict=False).alias("insee_pop"),
            pl.col("insee_log").str.strip_chars().cast(pl.Int64, strict=False).alias("insee_log"),
        ]
    )
    out = PROCESSED_DIR / "ssmsi_dep.parquet"
    out_df.write_parquet(out)
    return out


def main(*, force: bool = False) -> None:
    """Ensure referentials, download SSMSI files, and write normalized Parquet tables."""
    _ensure_referentials()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    paths = {spec["filename"]: _ensure_downloaded(spec, force=force) for spec in DATASETS}
    com_out = _process_communal(paths["ssmsi_communal.parquet"])
    dep_out = _process_departemental(paths["ssmsi_departemental.csv"])
    print(f"SSMSI datasets ready: {com_out.name}, {dep_out.name} (manifest: {MANIFEST_PATH})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest SSMSI recorded crime datasets.")
    parser.add_argument("--force", action="store_true", help="Re-download raw files.")
    args = parser.parse_args()
    main(force=args.force)
