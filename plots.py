from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "plots"
OUTPUT_DIR.mkdir(exist_ok=True)


def load_performance_data(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["iteration"] = df["iteration"].astype(int)
    return df


def build_values(df: pd.DataFrame, metric: str, cumulative: bool = True) -> tuple[list[list[float]], list[list[float]], list[float], list[float]]:
    human = [f"human{i}" for i in range(1, 6)]
    mouse = [f"mouse{i}" for i in range(1, 6)]
    per_iteration_human: list[list[float]] = []
    per_iteration_mouse: list[list[float]] = []

    for iteration in sorted(df["iteration"].unique()):
        iteration_row = df[df["iteration"] == iteration].set_index("request")

        human_values = [float(iteration_row.at[label, metric]) for label in human]
        mouse_values = [float(iteration_row.at[label, metric]) for label in mouse]
        if cumulative:
            human_values = [0.0] + np.cumsum(human_values).tolist()
            mouse_values = [0.0] + np.cumsum(mouse_values).tolist()

        per_iteration_human.append(human_values)
        per_iteration_mouse.append(mouse_values)

    average_human = (
        np.mean(np.asarray(per_iteration_human), axis=0).tolist() if per_iteration_human else []
    )
    average_mouse = (
        np.mean(np.asarray(per_iteration_mouse), axis=0).tolist() if per_iteration_mouse else []
    )
    return per_iteration_human, per_iteration_mouse, average_human, average_mouse


def plot_metric(metric: str, title: str, y_label: str, cumulative: bool = True):
    gene_df = load_performance_data(ROOT / "gene-viewer" / "performance_results.csv")
    jb_df = load_performance_data(ROOT / "jbrowse" / "performance_results.csv")
    d3gb_df = load_performance_data(ROOT / "d3gb" / "performance_results.csv")

    if metric in ("storage_diff", "peak_ram"):
        for df in (gene_df, jb_df, d3gb_df):
            if metric not in df.columns:
                continue
            df[metric] = df[metric] / (1024**3)
            df[metric] = df[metric].round(6)

    human = [f"human{i}" for i in range(1, 6)]
    mouse = [f"mouse{i}" for i in range(1, 6)]
    labels = human + mouse

    human_positions = list(range(len(human) + 1))
    mouse_positions = [len(human) + 1 + i for i in range(len(mouse) + 1)]
    xtick_positions = human_positions[1:] + mouse_positions[1:]
    if not cumulative:
        # no leading zero point when values are not summed up
        human_positions = human_positions[1:]
        mouse_positions = mouse_positions[1:]

    fig, ax = plt.subplots(figsize=(16, 8))

    for tool_name, df, color in [
        ("GeneViewer", gene_df, "#4C78A8"),
        ("JBrowse", jb_df, "#F58518"),
        ("D3GB", d3gb_df, "#54A24B"),
    ]:
        if metric not in df.columns:
            print(f"Skipping {tool_name} for {metric}: column missing, rerun its benchmark")
            continue
        per_iteration_human, per_iteration_mouse, average_human, average_mouse = build_values(df, metric, cumulative)

        for values in per_iteration_human:
            ax.plot(
                human_positions,
                values,
                color=color,
                alpha=0.3,
                linewidth=0.7,
            )

        for values in per_iteration_mouse:
            ax.plot(
                mouse_positions,
                values,
                color=color,
                alpha=0.3,
                linewidth=0.7,
            )

        ax.plot([], [], color=color, alpha=0.3, linewidth=0.7, label=f"{tool_name} iterations")

        if average_human:
            ax.plot(
                human_positions,
                average_human,
                color=color,
                linewidth=1.0,
                alpha=1.0,
                marker="o",
                markersize=3,
                markerfacecolor=color,
                markeredgecolor=color,
            )
            for x, y in zip(human_positions, average_human):
                ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7, color=color, weight="bold")

        if average_mouse:
            ax.plot(
                mouse_positions,
                average_mouse,
                color=color,
                linewidth=1.0,
                alpha=1.0,
                marker="o",
                markersize=3,
                markerfacecolor=color,
                markeredgecolor=color,
            )
            for x, y in zip(mouse_positions, average_mouse):
                ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7, color=color, weight="bold")

        diffs = []
        for values in per_iteration_human:
            diffs.extend(np.abs(np.asarray(values) - np.asarray(average_human)))
        for values in per_iteration_mouse:
            diffs.extend(np.abs(np.asarray(values) - np.asarray(average_mouse)))
        mean_delta = float(np.mean(diffs)) if diffs else 0.0
        ax.plot([], [], color=color, linewidth=1.5, label=f"{tool_name} avg (Δ={mean_delta:.2f})")

    ax.set_xticks(xtick_positions)
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_xlabel("Request")
    ax.set_ylabel(y_label)
    ax.set_title(title)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left")
    fig.tight_layout()

    output_path = OUTPUT_DIR / (f"{metric}_cumulative.png" if cumulative else f"{metric}.png")
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    print(f"Saved {output_path}")


if __name__ == "__main__":
    plot_metric("time_taken", "Execution Time", "Cumulative execution time (s)")
    plot_metric("storage_diff", "Storage Usage", "Cumulative storage usage (GB)")
    plot_metric("peak_ram", "Peak RAM Usage", "Peak RAM usage per request (GB)", cumulative=False)
