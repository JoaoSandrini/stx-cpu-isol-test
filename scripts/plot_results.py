import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
OUT_DIR = ROOT / "plots"
OUT_DIR.mkdir(exist_ok=True)
PDF_DIR = OUT_DIR / "pdfs"
PDF_DIR.mkdir(exist_ok=True)

FILES = [
    (RESULTS_DIR / "results-isol-on-single.json", "Baseline - Isolation ON"),
    (RESULTS_DIR / "results-isol-off-single.json", "Baseline - Isolation OFF"),
    (RESULTS_DIR / "results-isol-on-concurrent-stress.json", "CPU Contention - Isolation ON"),
    (RESULTS_DIR / "results-isol-off-concurrent-stress.json", "CPU Contention - Isolation OFF"),
]

METRIC_KEY = "http_req_duration"

def read_durations(path: Path):
    vals = []
    if not path.exists():
        print(f"WARNING: {path} not found, skipping")
        return vals
    with open(path, "r") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get("metric") == METRIC_KEY and obj.get("type") == "Point":
                data = obj.get("data") or {}
                v = data.get("value")
                if v is not None:
                    try:
                        vals.append(float(v))
                    except Exception:
                        pass
    return vals


def plot_timeseries(all_vals, labels):
    n = len(all_vals)
    fig, axes = plt.subplots(n, 1, figsize=(10, 2.5 * n), sharey=False)
    if n == 1:
        axes = [axes]
    colors = ['#2b8cbe', '#f03b20']
    for i, (vals, label) in enumerate(zip(all_vals, labels)):
        ax = axes[i]
        if len(vals) == 0:
            ax.text(0.5, 0.5, 'no data', ha='center', va='center')
            ax.set_title(label)
            continue
        c = colors[i % len(colors)]
        ax.scatter(range(len(vals)), vals, s=6, alpha=0.6, color=c)
        ax.set_title(label)
        ax.set_xlabel('Request Number')
        ax.set_ylabel('HTTP Req. Response Time (ms)')
        ax.grid(alpha=0.2)
    fig.tight_layout()
    base = 'requests_timeseries'
    out_png = OUT_DIR / f'{base}.png'
    out_pdf = PDF_DIR / f'{base}.pdf'
    fig.savefig(out_png)
    fig.savefig(out_pdf)
    plt.close(fig)
    print(f'Wrote timeseries plots: {out_png}, {out_pdf}')


def plot_grouped_strip(all_vals, labels):
    groups = len(all_vals)
    x = np.arange(groups)
    plt.figure(figsize=(10,4))
    jitter = 0.06
    colors = ['#2b8cbe', '#f03b20']
    for i, vals in enumerate(all_vals):
        if not vals:
            continue
        xs = np.random.normal(loc=x[i], scale=jitter, size=len(vals))
        plt.scatter(xs, vals, s=10, color=colors[i % len(colors)], alpha=0.6, label=labels[i])
    plt.xticks(x, ['Baseline', 'Baseline', 'CPU Contention', 'CPU Contention'])
    from matplotlib.lines import Line2D
    legend_elems = [Line2D([0], [0], marker='o', color='w', label='Isolation ON', markerfacecolor=colors[0], markersize=8),
                    Line2D([0], [0], marker='o', color='w', label='Isolation OFF', markerfacecolor=colors[1], markersize=8)]
    plt.legend(handles=legend_elems, title='CPU Core Isolation')
    plt.ylabel('HTTP Req. Response Time (ms)')
    plt.title('Per-request response times — Baseline and CPU Contention')
    plt.grid(alpha=0.2)
    base = 'requests_grouped_strip'
    out_png = OUT_DIR / f'{base}.png'
    out_pdf = PDF_DIR / f'{base}.pdf'
    plt.tight_layout()
    plt.savefig(out_png)
    plt.savefig(out_pdf)
    plt.close()
    print(f'Wrote grouped strip plots: {out_png}, {out_pdf}')


def plot_histograms(all_vals, labels):
    """Plot per-test histograms (one subplot per test)."""
    freedman_diaconis_bins_list = [freedman_diaconis_bins(vals) for vals in all_vals if vals]
    if freedman_diaconis_bins_list:
        print('Using Freedman-Diaconis bin counts per test:', freedman_diaconis_bins_list)
    n = len(all_vals)
    fig, axes = plt.subplots(n, 1, figsize=(8, 2.5 * n), sharex=True)
    if n == 1:
        axes = [axes]
    colors = ['#2b8cbe', '#f03b20']
    for i, (vals, label) in enumerate(zip(all_vals, labels)):
        ax = axes[i]
        if not vals:
            ax.text(0.5, 0.5, 'no data', ha='center', va='center')
            ax.set_title(label)
            continue
        c = colors[i % len(colors)]
        ax.hist(vals, bins=freedman_diaconis_bins(vals), color=c, alpha=0.75)
        ax.set_yscale('log')
        ax.set_xscale('log')
        ax.set_title(label)
        ax.set_ylabel('count')
        ax.grid(alpha=0.15)
    axes[-1].set_xlabel('HTTP Req. Response Time (ms)')
    fig.tight_layout()
    base = 'requests_histogram'
    out_png = OUT_DIR / f'{base}.png'
    out_pdf = PDF_DIR / f'{base}.pdf'
    fig.savefig(out_png)
    fig.savefig(out_pdf)
    plt.close(fig)
    print(f'Wrote histogram plots: {out_png}, {out_pdf}')

def freedman_diaconis_bins(data):
    q25, q75 = np.percentile(data, [25, 75])
    iqr = q75 - q25
    n = len(data)
    bin_width = 2 * iqr / (n ** (1/3))
    if bin_width <= 0:
        return 100
    return max(10, int((max(data) - min(data)) / bin_width))

def plot_cdfs(all_vals, labels):
    colors = ['#2b8cbe', '#f03b20']

    def _draw(indices, out_name, title):
        plt.figure(figsize=(10, 6))
        any_data = False
        for idx in indices:
            if idx >= len(all_vals):
                continue
            vals = all_vals[idx]
            if not vals:
                continue
            any_data = True
            s = np.sort(np.asarray(vals))
            y = np.arange(1, len(s) + 1) / float(len(s))
            pair_pos = idx % 2
            plt.step(s, y, where='post', label=labels[idx], color=colors[pair_pos], alpha=0.7)
        if not any_data:
            print(f'No data for {out_name}, skipping')
            return
        plt.xscale('log')
        plt.xlabel('HTTP Req. Response Time (ms)')
        plt.ylabel('CDF')
        plt.title(title)
        plt.grid(alpha=0.15)
        plt.legend()
        base = out_name.rsplit('.', 1)[0]
        out_png = OUT_DIR / f'{base}.png'
        out_pdf = PDF_DIR / f'{base}.pdf'
        plt.tight_layout()
        plt.savefig(out_png)
        plt.savefig(out_pdf)
        plt.close()
        print(f'Wrote CDF plots: {out_png}, {out_pdf}')

    _draw([0, 1], 'requests_cdf_baseline.png', 'CDF — Baseline (Isolation ON vs OFF)')

    _draw([2, 3], 'requests_cdf_stress.png', 'CDF — CPU Contention (Isolation ON vs OFF)')


def main():
    all_vals = []
    labels = []
    for p, label in FILES:
        vals = read_durations(p)
        all_vals.append(vals)
        labels.append(label)
        print(f"Read {len(vals)} samples from {p.name}")

    plot_timeseries(all_vals, labels)

    plot_grouped_strip(all_vals, labels)

    plot_histograms(all_vals, labels)

    plot_cdfs(all_vals, labels)

    print('Done. Plots in', OUT_DIR)

if __name__ == '__main__':
    main()
