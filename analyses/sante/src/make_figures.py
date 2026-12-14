"""Generate publication-grade figures for the DREES APL healthcare analysis."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import polars as pl

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
if str(ANALYSIS_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR / "src"))

from run_queries import get_connection  # noqa: E402

FIG_DIR = ANALYSIS_DIR / "outputs" / "figures"
SQL_DIR = ANALYSIS_DIR / "sql"

PAPER = "#faf9f5"
INK = "#202c32"
MUTED = "#626965"
LINE = "#d4d7cf"
TOTAL_COLOR = "#365c45"
AGE65_COLOR = "#b85d3b"


def _setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "axes.edgecolor": LINE,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def make_fig_departements_cliff(con) -> Path:
    """Figure 1: Dumbbell chart of lowest 15 & highest 10 departments (Total vs <=65)."""
    sql = (SQL_DIR / "04_ranking_departemental_pondere.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl()
    subset = pl.concat([df.head(15), df.tail(10)]).sort("apl_total_pondere", descending=False)

    deps = subset["dep"].to_list()
    tot = subset["apl_total_pondere"].to_list()
    a65 = subset["apl_65_pondere"].to_list()
    drops = subset["pct_drop_65"].to_list()
    y = list(range(len(deps)))

    fig, ax = plt.subplots(figsize=(9.5, 8.2), dpi=180)
    for yi, t, s in zip(y, tot, a65):
        ax.plot([s, t], [yi, yi], color=LINE, linewidth=2.2, zorder=1)

    ax.axhline(14.5, color=MUTED, linewidth=0.9, linestyle=":", alpha=0.7)
    ax.scatter(a65, y, color=AGE65_COLOR, s=48, label="Médecins ≤ 65 ans", zorder=3)
    ax.scatter(tot, y, color=TOTAL_COLOR, s=48, label="Tous généralistes", zorder=3)

    for yi, t, d in zip(y, tot, drops):
        ax.text(t + 0.08, yi, f"{d:.1f} %", va="center", fontsize=7.8, color=MUTED)

    ax.set_yticks(y)
    ax.set_yticklabels([f"Dép. {d}" for d in deps], fontsize=8.5)
    ax.set_xlabel("APL moyen pondéré (consultations / habitant standardisé, 2024)", fontsize=10, labelpad=8)
    ax.set_xlim(1.0, 6.2)
    ax.grid(axis="x", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Accessibilité aux généralistes (APL 2024) : impact du départ des > 65 ans",
        fontsize=12.5,
        fontweight="bold",
        x=0.125,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.125,
        0.935,
        "15 départements les moins dotés et 10 les mieux dotés (pondération par population standardisée).",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.text(
        0.125,
        0.01,
        "Source : DREES (APL médecins généralistes 2024, France hors Mayotte) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "01_apl_total_vs_65_departements.png"
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_deciles_2024(con) -> Path:
    """Figure 2: Communal APL 2024 by decile (Total vs <=65 weighted means)."""
    sql = (SQL_DIR / "02_deciles_apl_2024.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl().sort("decil_apl")

    deciles = [f"D{d}" for d in df["decil_apl"].to_list()]
    tot = df["apl_pondere"].to_list()
    a65 = df["apl_65_pondere"].to_list()
    x = list(range(len(deciles)))
    w = 0.38

    fig, ax = plt.subplots(figsize=(9.5, 5.4), dpi=180)
    ax.bar([xi - w / 2 for xi in x], tot, width=w, color=TOTAL_COLOR, label="Tous généralistes")
    ax.bar([xi + w / 2 for xi in x], a65, width=w, color=AGE65_COLOR, label="Médecins ≤ 65 ans")

    for xi, val in zip(x, tot):
        ax.text(xi - w / 2, val + 0.1, f"{val:.2f}", ha="center", fontsize=7.6, color=INK)
    for xi, val in zip(x, a65):
        ax.text(xi + w / 2, val + 0.1, f"{val:.2f}", ha="center", fontsize=7.6, color=MUTED)

    ax.set_xticks(x)
    ax.set_xticklabels(deciles, fontsize=9.5)
    ax.set_ylabel("APL moyen pondéré (2024)", fontsize=10)
    ax.set_ylim(0, 6.2)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Distribution communale de l'APL 2024 par décile : effet du seuil d'âge (≤ 65 ans)",
        fontsize=12.5,
        fontweight="bold",
        x=0.08,
        ha="left",
        y=0.96,
    )
    fig.text(
        0.08,
        0.915,
        "Déciles calculés sur 34 890 communes (sans seuil normatif de « désert médical »).",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.text(
        0.08,
        0.015,
        "Source : DREES (APL 2024, France hors Mayotte) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "02_deciles_apl_2024_distribution.png"
    fig.tight_layout(rect=(0.01, 0.04, 1, 0.89))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_territoire(con) -> Path:
    """Figure 3: Two-panel territorial view (Poverty quartiles & QPV comparison)."""
    sql = (SQL_DIR / "05_apl_pauvrete_qpv.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl()

    no_qpv = df.filter((pl.col("flag_qpv") == 0) & pl.col("quartile_pauvrete").is_not_null()).sort(
        "quartile_pauvrete"
    )
    with_qpv = df.filter((pl.col("flag_qpv") == 1) & pl.col("quartile_pauvrete").is_not_null()).sort(
        "quartile_pauvrete"
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2), dpi=180)

    # Left: Poverty quartiles for non-QPV communes (Total vs <=65)
    qs = [f"Q{q}" for q in no_qpv["quartile_pauvrete"].to_list()]
    x = list(range(len(qs)))
    w = 0.36
    ax1.bar([xi - w / 2 for xi in x], no_qpv["apl_total_pondere"].to_list(), width=w, color=TOTAL_COLOR, label="Tous généralistes")
    ax1.bar([xi + w / 2 for xi in x], no_qpv["apl_65_pondere"].to_list(), width=w, color=AGE65_COLOR, label="Médecins ≤ 65 ans")
    ax1.set_xticks(x)
    ax1.set_xticklabels(qs)
    ax1.set_xlabel("Quartile de pauvreté communale (Q1 = plus aisé, Q4 = plus pauvre)", fontsize=8.8)
    ax1.set_ylabel("APL moyen pondéré (2024)", fontsize=9.5)
    ax1.set_ylim(0, 5.0)
    ax1.set_title("Communes sans QPV (n = 3 569 non confidentielles)", fontsize=10.2, fontweight="bold", pad=10)
    ax1.legend(frameon=False, loc="upper right", fontsize=8.2)
    ax1.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    # Right: Poverty quartiles for QPV communes
    qs2 = [f"Q{q}" for q in with_qpv["quartile_pauvrete"].to_list()]
    x2 = list(range(len(qs2)))
    ax2.bar([xi - w / 2 for xi in x2], with_qpv["apl_total_pondere"].to_list(), width=w, color=TOTAL_COLOR, label="Tous généralistes")
    ax2.bar([xi + w / 2 for xi in x2], with_qpv["apl_65_pondere"].to_list(), width=w, color=AGE65_COLOR, label="Médecins ≤ 65 ans")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(qs2)
    ax2.set_xlabel("Quartile de pauvreté communale (Filosofi 2021)", fontsize=8.8)
    ax2.set_ylabel("APL moyen pondéré (2024)", fontsize=9.5)
    ax2.set_ylim(0, 5.0)
    ax2.set_title("Communes avec QPV (n = 782 non confidentielles)", fontsize=10.2, fontweight="bold", pad=10)
    ax2.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "APL 2024 selon la pauvreté communale et la présence de QPV (hors secret statistique)",
        fontsize=12.5,
        fontweight="bold",
        x=0.06,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.06,
        0.015,
        "Sources : DREES (APL 2024), INSEE (Filosofi 2021, CONF_STATUS='F', hors 971/973/976), ANCT (QPV 2024).",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "03_apl_territoire_qpv_pauvrete.png"
    fig.tight_layout(rect=(0.02, 0.045, 0.99, 0.91))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def main() -> None:
    """Generate all healthcare accessibility figures."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_style()
    con = get_connection()
    try:
        paths = [
            make_fig_departements_cliff(con),
            make_fig_deciles_2024(con),
            make_fig_territoire(con),
        ]
    finally:
        con.close()
    for path in paths:
        print(f"Generated {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
