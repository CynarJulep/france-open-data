"""Execute all numbered DuckDB SQL queries for the recorded crime analysis."""

from __future__ import annotations

from pathlib import Path
import duckdb

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = ANALYSIS_DIR.parent.parent
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"
SQL_DIR = ANALYSIS_DIR / "sql"


def get_connection() -> duckdb.DuckDBPyConnection:
    """Create an in-memory DuckDB connection with views over processed Parquet files."""
    con = duckdb.connect(":memory:")
    views = {
        "ssmsi_com": PROCESSED_DIR / "ssmsi_com.parquet",
        "ssmsi_dep": PROCESSED_DIR / "ssmsi_dep.parquet",
        "cog_commune": CORE_PROCESSED / "cog_commune.parquet",
        "filosofi": CORE_PROCESSED / "filosofi.parquet",
        "qpv_commune": CORE_PROCESSED / "qpv_commune.parquet",
    }
    for name, path in views.items():
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    return con


def main() -> None:
    """Run all SQL files in order and display summary rows."""
    con = get_connection()
    try:
        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            print(f"\n=== {sql_file.name} ===")
            query = sql_file.read_text(encoding="utf-8")
            rel = con.sql(query)
            print(rel.show(max_rows=35))
    finally:
        con.close()


if __name__ == "__main__":
    main()
