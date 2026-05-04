"""
Geração de gráficos de resultados do benchmark.
Produz visualizações com tema escuro profissional para comparação de modelos.
"""

import json
import os
from typing import List, Dict

import matplotlib
matplotlib.use("Agg")  # Backend não-interativo
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from config import BENCHMARK_CONFIG


COLORS = {
    "specialist": "#0072B2",
    "generalist": "#E69F00",
    "accent1": "#009E73",
    "accent2": "#F0E442",
    "accent3": "#56B4E9",
    "accent4": "#D55E00",
    "accent5": "#CC79A7",
    "accent6": "#880000",
    "bg": "#0F1117",
    "surface": "#1A1D2E",
    "text": "#E2E8F0",
    "text_dim": "#94A3B8",
    "grid": "#2D3148",
}

MODEL_COLORS = [
    "#0072B2", "#E69F00", "#009E73", "#F0E442",
    "#56B4E9", "#D55E00", "#CC79A7", "#880000",
]

def _apply_theme():
    """Aplica tema escuro global ao matplotlib."""
    plt.rcParams.update({
        "figure.facecolor": COLORS["bg"],
        "axes.facecolor": COLORS["surface"],
        "axes.edgecolor": COLORS["grid"],
        "axes.labelcolor": COLORS["text"],
        "text.color": COLORS["text"],
        "xtick.color": COLORS["text_dim"],
        "ytick.color": COLORS["text_dim"],
        "grid.color": COLORS["grid"],
        "grid.alpha": 0.4,
        "font.family": "sans-serif",
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
    })


def _load_results() -> List[dict]:
    """Carrega resultados do benchmark a partir do JSON."""
    path = os.path.join(BENCHMARK_CONFIG["results_dir"], "benchmark_results.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _short_name(name: str) -> str:
    """Encurta nome do modelo para caber nos gráficos."""
    # Remover parênteses com provedor
    if "(" in name:
        name = name[:name.index("(")].strip()
    # Limitar comprimento
    return name[:20] if len(name) > 20 else name


# Gráfico 1: Acurácia geral por modelo
def plot_overall_accuracy(results: List[dict], output_dir: str):
    """Gráfico de barras horizontais — acurácia geral de cada modelo."""
    _apply_theme()

    # Ordenar por acurácia
    results_sorted = sorted(results, key=lambda x: x["accuracy"])
    names = [_short_name(r["model_name"]) for r in results_sorted]
    accuracies = [r["accuracy"] for r in results_sorted]
    categories = [r["category"] for r in results_sorted]
    colors = [COLORS["specialist"] if c == "specialist" else COLORS["generalist"] for c in categories]

    fig, ax = plt.subplots(figsize=(12, max(6, len(names) * 0.9)))

    bars = ax.barh(names, accuracies, color=colors, height=0.6, edgecolor="none", alpha=0.9)

    # Valores nas barras
    for bar, acc in zip(bars, accuracies):
        ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height()/2,
                f"{acc:.1f}%", va="center", fontsize=11, fontweight="bold",
                color=COLORS["text"])

    ax.set_xlabel("Accuracy (%)", fontsize=12)
    ax.set_title("Overall Benchmark Accuracy by Model", fontsize=16, pad=15)
    ax.set_xlim(70, max(accuracies) * 1.15 if accuracies else 100)
    ax.grid(axis="x", alpha=0.3)
    ax.invert_yaxis()

    # Legenda
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=COLORS["specialist"], label="Financial Specialist"),
        Patch(facecolor=COLORS["generalist"], label="Generalist"),
    ]
    ax.legend(handles=legend_elements, loc="lower right", fontsize=10,
              facecolor=COLORS["surface"], edgecolor=COLORS["grid"])

    plt.tight_layout()
    path = os.path.join(output_dir, "01_overall_accuracy.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Gráfico 2: Acurácia por categoria
def plot_category_accuracy(results: List[dict], output_dir: str):
    """Gráfico de barras agrupadas — acurácia por categoria para cada modelo."""
    _apply_theme()

    # Coletar todas as categorias
    all_cats = set()
    for r in results:
        all_cats.update(r["per_category"].keys())
    categories = sorted(all_cats)

    n_models = len(results)
    n_cats = len(categories)
    bar_width = 0.8 / n_models
    x = np.arange(n_cats)

    fig, ax = plt.subplots(figsize=(max(14, n_cats * 2.5), 8))

    for i, r in enumerate(results):
        accs = []
        for cat in categories:
            if cat in r["per_category"]:
                accs.append(r["per_category"][cat].get("accuracy", 0))
            else:
                accs.append(0)
        offset = (i - n_models / 2 + 0.5) * bar_width
        bars = ax.bar(x + offset, accs, bar_width * 0.85,
                      label=_short_name(r["model_name"]),
                      color=MODEL_COLORS[i % len(MODEL_COLORS)],
                      alpha=0.85, edgecolor="none")

    cat_labels = [c.replace("_", " ").title() for c in categories]
    ax.set_xticks(x)
    ax.set_xticklabels(cat_labels, rotation=30, ha="right", fontsize=10)
    ax.set_ylabel("Accuracy (%)", fontsize=12)
    ax.set_title("Accuracy by Financial Task Category", fontsize=16, pad=15)
    ax.set_ylim(0, 105)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9,
              facecolor=COLORS["surface"], edgecolor=COLORS["grid"], ncol=2)

    plt.tight_layout()
    path = os.path.join(output_dir, "02_category_accuracy.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Gráfico 3: Curva de dificuldade
def plot_difficulty_curve(results: List[dict], output_dir: str):
    """Gráfico de linhas — como a acurácia varia por dificuldade."""
    _apply_theme()

    diff_order = ["easy", "medium", "hard"]
    fig, ax = plt.subplots(figsize=(10, 7))

    for i, r in enumerate(results):
        accs = []
        for diff in diff_order:
            if diff in r["per_difficulty"]:
                accs.append(r["per_difficulty"][diff].get("accuracy", 0))
            else:
                accs.append(0)
        color = MODEL_COLORS[i % len(MODEL_COLORS)]
        ax.plot(diff_order, accs, marker="o", linewidth=2.5, markersize=8,
                label=_short_name(r["model_name"]), color=color, alpha=0.9)

    ax.set_xlabel("Difficulty Level", fontsize=12)
    ax.set_ylabel("Accuracy (%)", fontsize=12)
    ax.set_title("Accuracy vs. Question Difficulty", fontsize=16, pad=15)
    ax.set_ylim(70, 105)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=9,
              facecolor=COLORS["surface"], edgecolor=COLORS["grid"])

    plt.tight_layout()
    path = os.path.join(output_dir, "03_difficulty_curve.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Gráfico 4: Latência média por modelo
def plot_latency(results: List[dict], output_dir: str):
    """Gráfico de barras — latência média de resposta."""
    _apply_theme()

    results_sorted = sorted(results, key=lambda x: x["avg_latency"])
    names = [_short_name(r["model_name"]) for r in results_sorted]
    latencies = [r["avg_latency"] for r in results_sorted]
    colors = [COLORS["specialist"] if r["category"] == "specialist"
              else COLORS["generalist"] for r in results_sorted]

    fig, ax = plt.subplots(figsize=(12, max(6, len(names) * 0.9)))

    bars = ax.barh(names, latencies, color=colors, height=0.6, alpha=0.9, edgecolor="none")
    for bar, lat in zip(bars, latencies):
        ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2,
                f"{lat:.2f}s", va="center", fontsize=11, fontweight="bold",
                color=COLORS["text"])

    ax.set_xlabel("Average Latency (seconds)", fontsize=12)
    ax.set_title("Average Response Latency by Model", fontsize=16, pad=15)
    ax.grid(axis="x", alpha=0.3)
    ax.invert_yaxis()

    plt.tight_layout()
    path = os.path.join(output_dir, "04_latency.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Gráfico 5: Radar chart — comparação multidimensional
def plot_radar(results: List[dict], output_dir: str):
    """Gráfico radar — comparação multidimensional entre modelos."""
    _apply_theme()

    all_cats = set()
    for r in results:
        all_cats.update(r["per_category"].keys())
    categories = sorted(all_cats)

    if len(categories) < 3:
        print("  Poucas categorias para o gráfico radar, pulando...")
        return

    n_cats = len(categories)
    angles = np.linspace(0, 2 * np.pi, n_cats, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(polar=True))
    ax.set_facecolor(COLORS["surface"])

    for i, r in enumerate(results):
        values = []
        for cat in categories:
            if cat in r["per_category"]:
                values.append(r["per_category"][cat].get("accuracy", 0))
            else:
                values.append(0)
        values += values[:1]

        color = MODEL_COLORS[i % len(MODEL_COLORS)]
        ax.plot(angles, values, "o-", linewidth=2, label=_short_name(r["model_name"]),
                color=color, alpha=0.8, markersize=5)
        ax.fill(angles, values, alpha=0.08, color=color)

    cat_labels = [c.replace("_", " ").title() for c in categories]
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(cat_labels, fontsize=9, color=COLORS["text"])
    ax.set_ylim(0, 100)
    ax.set_title("Multi-Dimensional Model Comparison", fontsize=16, pad=25, color=COLORS["text"])
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9,
              facecolor=COLORS["surface"], edgecolor=COLORS["grid"])
    ax.grid(color=COLORS["grid"], alpha=0.4)

    plt.tight_layout()
    path = os.path.join(output_dir, "05_radar_comparison.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Gráfico 6: Custo vs Acurácia (scatter)
def plot_cost_vs_accuracy(results: List[dict], output_dir: str):
    """Scatter plot — custo total vs. acurácia."""
    _apply_theme()

    fig, ax = plt.subplots(figsize=(10, 7))

    for i, r in enumerate(results):
        color = MODEL_COLORS[i % len(MODEL_COLORS)]
        marker = "D" if r["category"] == "specialist" else "o"
        ax.scatter(r["total_cost"], r["accuracy"], s=200, c=color,
                   marker=marker, edgecolors="white", linewidth=1.5, zorder=3, alpha=0.9)
        ax.annotate(_short_name(r["model_name"]),
                    (r["total_cost"], r["accuracy"]),
                    textcoords="offset points", xytext=(10, 5),
                    fontsize=9, color=COLORS["text"])

    ax.set_xlabel("Total API Cost (USD)", fontsize=12)
    ax.set_ylabel("Accuracy (%)", fontsize=12)
    ax.set_title("Cost-Efficiency: Accuracy vs. API Cost", fontsize=16, pad=15)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(output_dir, "06_cost_vs_accuracy.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {path}")


# Ponto de entrada
def generate_all_charts(results: List[dict] = None):
    """Gera todos os gráficos a partir dos resultados do benchmark."""
    output_dir = BENCHMARK_CONFIG["results_dir"]
    os.makedirs(output_dir, exist_ok=True)

    if results is None:
        results = _load_results()

    if not results:
        print("ERRO: Nenhum resultado encontrado para gerar gráficos.")
        return

    print(f"\nGerando gráficos em: {output_dir}/")
    plot_overall_accuracy(results, output_dir)
    plot_category_accuracy(results, output_dir)
    plot_difficulty_curve(results, output_dir)
    plot_latency(results, output_dir)
    plot_radar(results, output_dir)
    plot_cost_vs_accuracy(results, output_dir)
    print(f"\nTodos os gráficos gerados com sucesso!")


if __name__ == "__main__":
    generate_all_charts()
