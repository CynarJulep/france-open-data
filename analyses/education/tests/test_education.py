"""Data quality, join, SQL, and figure tests for the DEPP education analysis."""

from __future__ import annotations

from pathlib import Path
import sys

import polars as pl
import pytest

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = ANALYSIS_DIR.parent.parent
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"
SQL_DIR = ANALYSIS_DIR / "sql"
FIG_DIR = ANALYSIS_DIR / "outputs" / "figures"

PROCESSED_READY = all(
    p.exists()
    for p in [
        PROCESSED_DIR / "ips_colleges.parquet",
        PROCESSED_DIR / "ivac.parquet",
        CORE_PROCESSED / "cog_commune.parquet",
        CORE_PROCESSED / "filosofi.parquet",
        CORE_PROCESSED / "qpv_commune.parquet",
    ]
)

if str(ANALYSIS_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR / "src"))

from run_queries import get_connection  # noqa: E402


def test_sql_files_and_figures_exist() -> None:
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    assert len(sql_files) == 7
    for name in [
        "01_ips_vs_va_dnb.png",
        "02_gap_public_prive_academies.png",
        "03_ips_territoire_qpv_pauvrete.png",
    ]:
        fig = FIG_DIR / name
        assert fig.is_file(), f"Missing figure: {name}"
        assert fig.stat().st_size > 10_000, f"Figure too small: {name}"


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_row_counts_and_uniqueness() -> None:
    ips = pl.read_parquet(PROCESSED_DIR / "ips_colleges.parquet")
    ivac = pl.read_parquet(PROCESSED_DIR / "ivac.parquet")
    cog = pl.read_parquet(CORE_PROCESSED / "cog_commune.parquet")

    assert 20_000 <= len(ips) <= 25_000
    assert 25_000 <= len(ivac) <= 32_000

    assert ips.select(["uai", "annee_scolaire"]).is_unique().all()
    assert ivac.select(["uai", "session"]).is_unique().all()
    cog_com = cog.filter(pl.col("typecom") == "COM")
    assert cog_com["com"].is_unique().all()


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_no_imputed_ips_and_qpv_cleaned() -> None:
    ips = pl.read_parquet(PROCESSED_DIR / "ips_colleges.parquet")
    assert ips["ips"].null_count() > 0
    assert ips.filter(pl.col("ips") == 0.0).height == 0

    qpv = pl.read_parquet(CORE_PROCESSED / "qpv_commune.parquet")
    assert qpv["com"].n_unique() >= 830
    assert (qpv["com"].str.len_chars() == 5).all()
    assert not qpv["com"].str.contains("=|;").any()
    assert qpv.filter(pl.col("com").str.starts_with("2A") | pl.col("com").str.starts_with("2B")).height > 0


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_uai_join_and_all_sql_queries_execute() -> None:
    con = get_connection()
    try:
        qa_rows = con.sql((SQL_DIR / "01_qa_et_couverture.sql").read_text(encoding="utf-8")).fetchall()
        assert len(qa_rows) == 1
        qa = qa_rows[0]
        assert qa[6] / qa[5] >= 0.95

        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            rows = con.sql(sql_file.read_text(encoding="utf-8")).fetchall()
            assert len(rows) > 0, f"{sql_file.name} returned 0 rows"
    finally:
        con.close()
