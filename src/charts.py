import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import PercentFormatter

from src.download import DATA_DIR

FIGURES_DIR = DATA_DIR.parent / "reports" / "figures"
BLUE = "#257de0"
GRAY = "#c4c4c4"


def apply_style():
    sns.set_theme(style="white", rc={"axes.edgecolor": "#d0d0d0", "axes.titleweight": "bold"})
    plt.rcParams.update({"axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / f"{name}.png", dpi=150)
    return fig


def late_share_columns(labels, values, title, xlabel, name, highlight=None):
    highlight = highlight or []
    fig, ax = plt.subplots(figsize=(9, 4.5))
    colors = [BLUE if not highlight or label in highlight else GRAY for label in labels]
    bars = ax.bar([str(label) for label in labels], values, color=colors, width=0.6)
    ax.bar_label(bars, labels=[f"{value:.0%}" for value in values], padding=3, fontsize=9)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Flights arriving 15+ min late")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    return save(fig, name)


def plot_months(months):
    return late_share_columns(
        months["month"], months["late_share"],
        "Summer and December are the worst months to fly", "Month of 2025", "01_months", [6, 7, 12],
    )


def plot_hours(hours):
    return late_share_columns(
        hours["dep_hour"], hours["late_share"],
        "Delays build up during the day", "Scheduled departure hour", "02_hours",
    )


def plot_propagation(propagation):
    return late_share_columns(
        propagation["previous_flight"], propagation["late_share"],
        "Delays follow the aircraft to its next flight",
        "Arrival delay of the aircraft's previous flight", "03_propagation",
    )


def horizontal_bars(labels, values, title, xlabel, name, label_format):
    fig, ax = plt.subplots(figsize=(9, 0.33 * len(values) + 1.6))
    bars = ax.barh(labels, values, color=BLUE, height=0.6)
    ax.bar_label(bars, labels=[label_format.format(value) for value in values], padding=4, fontsize=9)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    return fig, ax, name


def plot_carriers(carriers):
    ordered = carriers.sort_values("late_share")
    fig, ax, name = horizontal_bars(
        ordered["name"], ordered["late_share"], "Late arrivals by airline",
        "Flights arriving 15+ min late", "04_carriers", "{:.1%}",
    )
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    return save(fig, name)


def plot_importance(importance):
    names = importance.index.str.replace("_", " ")
    fig, _, name = horizontal_bars(
        names, importance, "What the model relies on",
        "Drop in ROC AUC when the column is shuffled", "05_importance", "{:.3f}",
    )
    return save(fig, name)


def plot_deciles(deciles, average):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars = ax.bar(deciles.index.astype(str), deciles, color=BLUE, width=0.6)
    ax.bar_label(bars, labels=[f"{value:.0%}" for value in deciles], padding=3, fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
    ax.axhline(average, color="#666666", linewidth=1.5, linestyle=(0, (4, 3)), zorder=0)
    ax.text(-0.4, average + 0.008, f"average {average:.0%}", color="#444444", fontsize=9)
    ax.set_title("Flights the model ranks as riskier are late more often")
    ax.set_xlabel("Predicted risk, from lowest (1) to highest (10) tenth of flights")
    ax.set_ylabel("Flights arriving 15+ min late")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    return save(fig, "06_risk_deciles")
