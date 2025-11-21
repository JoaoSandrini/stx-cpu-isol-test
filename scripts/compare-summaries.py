import json
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "plots"
OUT.mkdir(exist_ok=True)

FILES = {
    "isol_on_single": "summaries/summary-isol-on-single.json",
    "isol_off_single": "summaries/summary-isol-off-single.json",
    "isol_on_concurrent": "summaries/summary-isol-on-concurrent-stress.json",
    "isol_off_concurrent": "summaries/summary-isol-off-concurrent-stress.json",
}

METRICS_TO_EXTRACT = [
    ("http_req_duration", "avg"),
    ("http_req_duration", "med"),
    ("http_req_duration", "p(90)"),
    ("http_req_duration", "p(95)"),
    ("http_req_waiting", "avg"),
    ("iterations", "count"),
    ("http_reqs", "count"),
    ("dropped_iterations", "count"),
]


def load_json(path: Path):
    with open(path, "r") as f:
        return json.load(f)


def pick_metric(metrics: dict, key_name: str):
    if key_name in metrics:
        return metrics[key_name]
    for k in metrics.keys():
        if k.startswith(key_name):
            return metrics[k]
    return None


def extract_metrics(file_path: Path):
    data = load_json(file_path)
    metrics = data.get("metrics", {})
    row = {"file": file_path.name}
    for mname, subkey in METRICS_TO_EXTRACT:
        m = pick_metric(metrics, mname)
        if m is None:
            row[f"{mname}.{subkey}"] = ""
            continue
        val = m.get(subkey) if isinstance(m, dict) else None
        row[f"{mname}.{subkey}"] = val if val is not None else ""
    row["checks.passes"] = metrics.get("checks", {}).get("passes", "")
    row["checks.fails"] = metrics.get("checks", {}).get("fails", "")
    row["data_sent.rate"] = metrics.get("data_sent", {}).get("rate", "")
    row["data_received.rate"] = metrics.get("data_received", {}).get("rate", "")
    return row


def main():
    rows = []
    for key, fname in FILES.items():
        path = ROOT / fname
        if not path.exists():
            print(f"WARNING: {path} not found, skipping")
            continue
        r = extract_metrics(path)
        r["id"] = key
        rows.append(r)

    if not rows:
        print("No summary files found. Exiting.")
        return

    csv_path = OUT / "summary_comparison.csv"
    fieldnames = list(rows[0].keys())
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

    print(f"Wrote CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    numeric_cols = [c for c in df.columns if c not in ("file", "id")]
    for c in numeric_cols:
        try:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        except Exception:
            pass

    order = ["isol_on_single", "isol_off_single", "isol_on_concurrent", "isol_off_concurrent"]
    df["order"] = df["id"].apply(lambda x: order.index(x) if x in order else 999)
    df = df.sort_values("order")

    df_indexed = df.set_index("id")

    import numpy as np

    def save_grouped_metric(metric_col, title, fname):
        loads = ["single", "concurrent"]
        isolates = ["isol_on", "isol_off"]
        load_labels = ["stress off (single)", "stress on (concurrent)"]

        values_per_load = []
        for load in loads:
            vals = []
            for iso in isolates:
                sid = f"{iso}_{load}"
                if sid in df_indexed.index:
                    v = df_indexed.at[sid, metric_col]
                    try:
                        vals.append(float(v))
                    except Exception:
                        vals.append(float('nan'))
                else:
                    vals.append(float('nan'))
            values_per_load.append(vals)

        isol_on_vals = [values_per_load[i][0] for i in range(len(loads))]
        isol_off_vals = [values_per_load[i][1] for i in range(len(loads))]

        x = np.arange(len(loads))
        width = 0.35

        plt.figure(figsize=(7,4))
        plt.bar(x - width/2, isol_on_vals, width, label="CPU Core Isolation ON", color="#2b8cbe")
        plt.bar(x + width/2, isol_off_vals, width, label="CPU Core Isolation OFF", color="#f03b20")

        plt.xticks(x, ["Baseline", "CPU Stress"])  
        plt.ylabel("HTTP Request Duration (ms)")
        plt.title(title)
        plt.legend()
        plt.tight_layout()
        outp = OUT / fname
        plt.savefig(outp)
        plt.close()
        print(f"Wrote plot: {outp}")

    save_grouped_metric("http_req_duration.avg", "Average HTTP Request Duration", "avg_grouped.png")
    save_grouped_metric("http_req_duration.med", "Median HTTP Request Duration", "med_grouped.png")

    print("All outputs written to:", OUT)

if __name__ == "__main__":
    main()
