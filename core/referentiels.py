"""Download and process shared French administrative referentials (COG, Filosofi, QPV)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import zipfile

import polars as pl

from core.download import download_file
from core.manifest import ManifestEntry, upsert_manifest_entry

CORE_DIR = Path(__file__).resolve().parent
RAW_DIR = CORE_DIR / "data" / "raw"
PROCESSED_DIR = CORE_DIR / "data" / "processed"
MANIFEST_PATH = CORE_DIR / "MANIFEST.json"

REFERENTIALS = [
    {
        "filename": "v_commune_2026.csv",
        "url": "https://www.insee.fr/fr/statistiques/fichier/8740222/v_commune_2026.csv",
        "source_page": "https://www.insee.fr/fr/information/8740222",
        "producer": "INSEE",
        "millesime": "2026-01-01",
        "license": "Licence Ouverte v2.0 (INSEE)",
        "notes": "Code Officiel Géographique (COG) au 1er janvier 2026.",
    },
    {
        "filename": "base-cc-filosofi-2021-geo2025_csv.zip",
        "url": "https://www.insee.fr/fr/statistiques/fichier/7756729/base-cc-filosofi-2021-geo2025_csv.zip",
        "source_page": "https://www.insee.fr/fr/statistiques/7756729",
        "producer": "INSEE",
        "millesime": "2021 (géographie 2025)",
        "license": "Licence Ouverte v2.0 (INSEE)",
        "notes": "Champ : métropole, Martinique et La Réunion (hors Guadeloupe, Guyane, Mayotte).",
    },
    {
        "filename": "listeqp2024-cog2025.csv",
        "url": "https://static.data.gouv.fr/resources/quartiers-prioritaires-de-la-politique-de-la-ville-qpv/20260721-095036/listeqp2024-cog2025.csv",
        "source_page": "https://www.data.gouv.fr/datasets/quartiers-prioritaires-de-la-politique-de-la-ville-qpv",
        "producer": "ANCT",
        "millesime": "2024 (COG 2025)",
        "license": "Licence Ouverte v2.0 (fr-lo)",
        "notes": "Liste des quartiers prioritaires de la politique de la ville (QPV).",
    },
]


def _ensure_downloaded(spec: dict[str, str], *, force: bool = False) -> Path:
    dest = RAW_DIR / spec["filename"]
    if dest.exists() and not force:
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


def _process_cog(raw_path: Path) -> Path:
    df = pl.read_csv(
        raw_path,
        separator=",",
        infer_schema=False,
        encoding="utf8",
    )
    rename_map = {col: col.lower() for col in df.columns}
    df = df.rename(rename_map).select(
        [
            pl.col("typecom").cast(pl.Utf8),
            pl.col("com").cast(pl.Utf8).str.zfill(5),
            pl.col("reg").cast(pl.Utf8),
            pl.col("dep").cast(pl.Utf8),
            pl.col("libelle").cast(pl.Utf8),
            pl.col("comparent").cast(pl.Utf8),
        ]
    )
    out = PROCESSED_DIR / "cog_commune.parquet"
    df.write_parquet(out)
    return out


def _process_filosofi(zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "r") as zf:
        data_member = next(
            (name for name in zf.namelist() if name.lower().endswith("_data.csv")),
            None,
        )
        if data_member is None:
            raise FileNotFoundError(f"No data CSV found inside {zip_path}")
        with zf.open(data_member) as handle:
            df = pl.read_csv(
                handle.read(),
                separator=";",
                infer_schema=False,
                encoding="utf8",
            )

    df = df.rename({col: col.lower() for col in df.columns})
    df = df.select(
        [
            pl.col("geo").cast(pl.Utf8),
            pl.col("geo_object").cast(pl.Utf8),
            pl.col("filosofi_measure").cast(pl.Utf8),
            pl.col("conf_status").cast(pl.Utf8),
            pl.col("obs_value")
            .cast(pl.Utf8)
            .str.strip_chars()
            .str.replace(",", ".")
            .cast(pl.Float64, strict=False)
            .alias("obs_value"),
        ]
    )
    out = PROCESSED_DIR / "filosofi.parquet"
    df.write_parquet(out)
    return out


def _process_qpv(raw_path: Path) -> Path:
    raw_bytes = raw_path.read_bytes()
    first_line = raw_bytes.splitlines()[0].decode("utf-8-sig", errors="replace")
    sep = ";" if first_line.count(";") >= first_line.count(",") else ","

    df = pl.read_csv(
        raw_bytes,
        separator=sep,
        infer_schema=False,
        encoding="utf8-lossy",
    )
    df = df.rename({col: col.strip().lower() for col in df.columns})

    cleaned = (
        df.select(
            [
                pl.col("code_qp").cast(pl.Utf8).str.strip_chars(),
                pl.col("lib_qp").cast(pl.Utf8).str.strip_chars(),
                pl.col("insee_reg").cast(pl.Utf8).str.strip_chars(),
                pl.col("insee_dep").cast(pl.Utf8).str.strip_chars(),
                pl.col("insee_com")
                .cast(pl.Utf8)
                .str.replace_all('"', "")
                .str.replace_all("=", "")
                .str.strip_chars()
                .str.split(";")
                .alias("com_list"),
            ]
        )
        .explode("com_list")
        .with_columns(
            pl.col("com_list").str.strip_chars().str.zfill(5).alias("com")
        )
        .filter(pl.col("com").is_not_null() & (pl.col("com").str.len_chars() == 5))
        .select(["code_qp", "lib_qp", "insee_reg", "insee_dep", "com"])
        .unique()
    )

    out = PROCESSED_DIR / "qpv_commune.parquet"
    cleaned.write_parquet(out)
    return out


def main(*, force: bool = False) -> None:
    """Download and process COG, Filosofi, and QPV referentials."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    paths: dict[str, Path] = {}
    for spec in REFERENTIALS:
        paths[spec["filename"]] = _ensure_downloaded(spec, force=force)

    cog_out = _process_cog(paths["v_commune_2026.csv"])
    filo_out = _process_filosofi(paths["base-cc-filosofi-2021-geo2025_csv.zip"])
    qpv_out = _process_qpv(paths["listeqp2024-cog2025.csv"])

    print(
        f"Referentials ready: {cog_out.name}, {filo_out.name}, {qpv_out.name} "
        f"(sha256 manifest: {MANIFEST_PATH})"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest French administrative referentials.")
    parser.add_argument("--force", action="store_true", help="Re-download raw files.")
    args = parser.parse_args()
    main(force=args.force)
