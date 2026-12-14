"""Generate publication-grade figures for the SSMSI recorded crime analysis."""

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
GREEN = "#365c45"
TERRA = "#b85d3b"
SLATE = "#4a6572"
GOLD = "#a67c37"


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


def make_fig_concentration(con) -> Path:
    """Figure 1: Share of recorded facts in top 5% and top 10% of diffused communes (2025)."""
    sql = (SQL_DIR / "02_concentration_communes_2025.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl().sort("pct_top_5pct_communes", descending=False)

    labels = [
        f"{ind} ({unit})"
        for ind, unit in zip(df["indicateur"].to_list(), df["unite_de_compte"].to_list())
    ]
    top5 = df["pct_top_5pct_communes"].to_list()
    top10 = df["pct_top_10pct_communes"].to_list()
    y = list(range(len(labels)))
    h = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 7.6), dpi=180)
    ax.barh([yi - h / 2 for yi in y], top5, height=h, color=TERRA, label="Top 5 % des communes diffusées")
    ax.barh([yi + h / 2 for yi in y], top10, height=h, color=GREEN, alpha=0.85, label="Top 10 % des communes diffusées")

    for yi, v5 in zip(y, top5):
        ax.text(v5 + 1.0, yi - h / 2, f"{v5:.1f} %", va="center", fontsize=7.5, color=INK)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.2)
    ax.set_xlabel("Part des faits enregistrés diffusés (%, 2025)", fontsize=10, labelpad=8)
    ax.set_xlim(0, 114)
    ax.grid(axis="x", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Concentration communale des faits enregistrés (2025, communes diffusées)",
        fontsize=12.5,
        fontweight="bold",
        x=0.05,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.05,
        0.935,
        "Chaque indicateur est présenté séparément avec son unité de compte (est_diffuse = 'diff' uniquement).",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="lower right", fontsize=8.8)
    fig.text(
        0.05,
        0.01,
        "Source : Ministère de l'Intérieur — SSMSI (base communale 2025, géo 2026) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "01_concentration_communes_2025.png"
    fig.tight_layout(rect=(0.01, 0.03, 0.99, 0.92))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_evolution(con) -> Path:
    """Figure 2: Indexed evolution (2016 = 100) of 4 distinct indicators from departmental base."""
    sql = (SQL_DIR / "03_evolution_nationale_2016_2025.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl()

    series_spec = [
        ("Violences physiques intrafamiliales", "Violences intrafamiliales (Victime)", TERRA),
        ("Escroqueries et fraudes aux moyens de paiement", "Escroqueries & fraudes (Victime)", GOLD),
        ("Cambriolages de logement", "Cambriolages de logement (Infraction)", GREEN),
        ("Vols de véhicule", "Vols de véhicule (Véhicule)", SLATE),
    ]

    fig, ax = plt.subplots(figsize=(9.8, 5.6), dpi=180)
    ax.axhline(100, color=INK, linewidth=0.9, linestyle="--", alpha=0.55)

    for ind, label, color in series_spec:
        sub = df.filter(pl.col("indicateur") == ind).sort("annee")
        years = sub["annee"].to_list()
        idx = sub["index_2016_100"].to_list()
        ax.plot(years, idx, marker="o", markersize=4.5, linewidth=2.1, color=color, label=label)
        ax.text(years[-1] + 0.14, idx[-1], f"{idx[-1]:.1f}", va="center", fontsize=8.5, fontweight="bold", color=color)

    ax.set_xticks(list(range(2016, 2026)))
    ax.set_xlim(2015.8, 2025.7)
    ax.set_ylim(55, 245)
    ax.set_ylabel("Indice (base 100 en 2016)", fontsize=10)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Évolution nationale de quatre indicateurs enregistrés (2016–2025, base 100)",
        fontsize=12.5,
        fontweight="bold",
        x=0.08,
        ha="left",
        y=0.96,
    )
    fig.text(
        0.08,
        0.915,
        "Calcul sur la base départementale SSMSI (sans troncature communale). Délinquance enregistrée ≠ réelle.",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="upper left", fontsize=8.8)
    fig.text(
        0.08,
        0.015,
        "Source : Ministère de l'Intérieur — SSMSI (base départementale 2016–2025) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "02_evolution_indicateurs_2016_2025.png"
    fig.tight_layout(rect=(0.01, 0.04, 0.99, 0.89))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_qpv(con) -> Path:
    """Figure 3: Median 2025 rate (est_diffuse='diff') by QPV presence across 4 indicators."""
    sql = (SQL_DIR / "05_territoire_pauvrete_qpv_2025.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl()

    order = [
        ("Escroqueries et fraudes aux moyens de paiement", "Escroqueries\n(‰ hab.)"),
        ("Cambriolages de logement", "Cambriolages\n(‰ logements)"),
        ("Violences physiques intrafamiliales", "Violences intrafam.\n(‰ hab.)"),
        ("Vols de véhicule", "Vols de véhicule\n(‰ hab.)"),
    ]

    no_qpv_vals = []
    with_qpv_vals = []
    labels = []
    for ind, short_label in order:
        labels.append(short_label)
        v0 = df.filter((pl.col("indicateur") == ind) & (pl.col("flag_qpv") == 0))["taux_median_pour_mille"][0]
        v1 = df.filter((pl.col("indicateur") == ind) & (pl.col("flag_qpv") == 1))["taux_median_pour_mille"][0]
        no_qpv_vals.append(v0)
        with_qpv_vals.append(v1)

    x = list(range(len(labels)))
    w = 0.36

    fig, ax = plt.subplots(figsize=(9.5, 5.3), dpi=180)
    ax.bar([xi - w / 2 for xi in x], no_qpv_vals, width=w, color=GREEN, label="Commune sans QPV (diffusée)")
    ax.bar([xi + w / 2 for xi in x], with_qpv_vals, width=w, color=TERRA, label="Commune avec QPV (diffusée)")

    for xi, v0, v1 in zip(x, no_qpv_vals, with_qpv_vals):
        ax.text(xi - w / 2, v0 + 0.14, f"{v0:.2f}", ha="center", fontsize=8.5, color=INK)
        ax.text(xi + w / 2, v1 + 0.14, f"{v1:.2f}", ha="center", fontsize=8.5, color=INK)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Taux médian pour 1 000 (2025)", fontsize=10)
    ax.set_ylim(0, 7.4)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Taux médians enregistrés en 2025 selon la présence d'un QPV dans la commune",
        fontsize=12.5,
        fontweight="bold",
        x=0.08,
        ha="left",
        y=0.96,
    )
    fig.text(
        0.08,
        0.915,
        "Comparaison descriptive sur communes diffusées (est_diffuse = 'diff') ; sans lien causal.",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    fig.text(
        0.08,
        0.015,
        "Sources : SSMSI (2025, géo 2026) · ANCT (QPV 2024, géo 2025) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "03_taux_qpv_2025.png"
    fig.tight_layout(rect=(0.01, 0.04, 1, 0.89))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def main() -> None:
    """Generate all recorded crime analysis figures."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_style()
    con = get_connection()
    try:
        paths = [
            make_fig_concentration(con),
            make_fig_evolution(con),
            make_fig_qpv(con),
        ]
    finally:
        con.close()
    for path in paths:
        print(f"Generated {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
