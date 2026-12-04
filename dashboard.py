"""
ORBIT Payment Routing - Interactive Dashboard
Run with: streamlit run dashboard.py
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

try:
    from orbit.simulator.glue import PAYMENT_GATEWAY_CONFIGURATIONS
    from orbit.simulator.context import RAIL_DISTRIBUTION
    HAS_CONFIG = True
except ImportError:
    HAS_CONFIG = False


# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ORBIT Payment Routing Dashboard",
    page_icon="💳",
    layout="wide",
)

st.markdown(
    """
    <style>
    h1 { color: #2a5298; padding-bottom: 0.3rem; }
    h2, h3 { color: #1e3c72; }
    .stDataFrame { border: 1px solid #d0d7de; border-radius: 0.5rem; }
    div[data-testid="stMetricValue"] { font-size: 1.6rem; font-weight: 700; }
    div[data-testid="stMetricLabel"] { font-size: 0.85rem; opacity: 0.75; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── File discovery ───────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent

def find_result_files():
    """Recursively search for any file that might contain parsed results."""
    candidates = []
    for pattern in ("*.txt", "*.md", "*.log"):
        candidates.extend(PROJECT_ROOT.rglob(pattern))
    # Filter out obvious non-results
    filtered = []
    for f in candidates:
        if any(skip in f.parts for skip in ("__pycache__", ".venv", ".git", "node_modules")):
            continue
        # Must contain "Overall comparison" somewhere (quick check)
        try:
            head = f.read_text(encoding="utf-8", errors="ignore")[:8000]
            if "Overall comparison" in head or "Router | Txns" in head:
                filtered.append(f)
        except Exception:
            continue
    return sorted(filtered, key=lambda p: p.name)


def find_results_json():
    """Look for results.json anywhere in the project."""
    candidates = list(PROJECT_ROOT.rglob("results.json"))
    return candidates[0] if candidates else None


# ── Parsing ──────────────────────────────────────────────────────────────────
ROUTER_ORDER = [
    "Static Priority",
    "Circuit Breaker",
    "Rule Based Circuit Breaker",
    "Random Forest Batch",
    "LinUCB (Sequential)",
    "Discounted LinUCB (Sequential)",
    "LinUCB (Joint)",
    "Discounted LinUCB (Joint)",
]


def normalize_router_name(name):
    mapping = {
        "Rule Based Circuit Breaker": "Circuit Breaker",
        "Discounted LinUCB (Sequential)": "LinUCB (Sequential)",
        "Discounted LinUCB (Joint)": "LinUCB (Joint)",
        "Discounted-LinUCB-Sequential": "LinUCB (Sequential)",
        "Discounted-LinUCB-Joint": "LinUCB (Joint)",
    }
    return mapping.get(name.strip(), name.strip())


OVERALL_ROW_RE = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*([\d,]+)\s*\|\s*([\d.]+)%\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|",
    re.MULTILINE,
)

RAIL_ROW_RE = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*([\d,]+)\s*\|\s*([\d.]+)%\s*\|",
    re.MULTILINE,
)


def parse_file(path: Path):
    """Return list of runs: [{label, horizon, overall, per_rail}, ...]"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    runs = []

    # Split by "## Overall comparison" headings — each starts a new run
    parts = re.split(r"\n##\s+Overall comparison[^\n]*\n", text)

    for i, body in enumerate(parts[1:], start=1):
        # Everything until the next "## Overall comparison" is this run's body
        # Extract per-rail subsections from this run's body
        rail_sections = re.split(r"\n##\s+Per-rail PSR[^\n]*\n", body)
        overall_part = rail_sections[0]

        # Determine horizon
        horizon = None
        # Try to find horizon from the current run body first
        h_match = re.search(r"(?:Overall comparison|\()\s*(\d+)\s*-?\s*(?:second|s)", body)
        if h_match:
            horizon = int(h_match.group(1))
        else:
            # Look further back — most files label horizon above the table
            preceding = parts[i-1][-800:]
            h_match = re.search(r"Evaluation:\s*(\d+)s", preceding)
            if h_match:
                horizon = int(h_match.group(1))

        # Parse overall rows
        overall = {}
        for m in OVERALL_ROW_RE.finditer(overall_part):
            name = normalize_router_name(m.group(1))
            if name.lower() in ("router", "router "):
                continue
            try:
                overall[name] = {
                    "Txns": int(m.group(2).replace(",", "")),
                    "PSR": float(m.group(3)),
                    "Mean Lat (ms)": float(m.group(4)),
                    "P95 Lat (ms)": float(m.group(5)),
                    "Failed": int(m.group(6).replace(",", "")),
                    "Recovery Lag (txn)": int(m.group(7).replace(",", "")),
                    "Regret": float(m.group(8).replace(",", "")),
                }
            except ValueError:
                continue

        # Parse per-rail
        per_rail = {}
        for rs in rail_sections[1:]:
            head = rs.split("\n", 1)[0]
            rail_m = re.search(r"PSR[^\w]*([\w]+)", head)
            rail = rail_m.group(1) if rail_m else "UNKNOWN"
            routers = {}
            for m in RAIL_ROW_RE.finditer(rs):
                rname = normalize_router_name(m.group(1))
                if rname.lower() == "router":
                    continue
                try:
                    routers[rname] = {
                        "Txns": int(m.group(2).replace(",", "")),
                        "PSR": float(m.group(3)),
                    }
                except ValueError:
                    continue
            if routers:
                per_rail[rail] = routers

        if overall:
            label = f"Run {i}"
            if horizon:
                label = f"{horizon}s run"
            runs.append({
                "label": label,
                "horizon": horizon,
                "overall": overall,
                "per_rail": per_rail,
                "source_file": path.name,
            })

    # If no explicit "## Overall" section, fall back: try direct parse of whole file
    if not runs:
        overall = {}
        for m in OVERALL_ROW_RE.finditer(text):
            name = normalize_router_name(m.group(1))
            if name.lower() == "router":
                continue
            try:
                overall[name] = {
                    "Txns": int(m.group(2).replace(",", "")),
                    "PSR": float(m.group(3)),
                    "Mean Lat (ms)": float(m.group(4)),
                    "P95 Lat (ms)": float(m.group(5)),
                    "Failed": int(m.group(6).replace(",", "")),
                    "Recovery Lag (txn)": int(m.group(7).replace(",", "")),
                    "Regret": float(m.group(8).replace(",", "")),
                }
            except ValueError:
                continue
        if overall:
            h_match = re.search(r"Evaluation:\s*(\d+)s", text)
            horizon = int(h_match.group(1)) if h_match else None
            runs.append({
                "label": f"{horizon}s run" if horizon else path.stem,
                "horizon": horizon,
                "overall": overall,
                "per_rail": {},
                "source_file": path.name,
            })

    return runs


def load_json(path: Path):
    """Load multi-seed results.json → {horizon: {router: averaged_metrics}}"""
    data = json.loads(path.read_text())
    grouped = {}
    for row in data:
        h = row.get("horizon")
        grouped.setdefault(h, {}).setdefault(
            normalize_router_name(row["router"]), []
        ).append(row)

    aggregated = {}
    for h, routers in grouped.items():
        aggregated[h] = {}
        for name, rows in routers.items():
            aggregated[h][name] = {
                "Txns": int(np.mean([r["transactions"] for r in rows])),
                "PSR": float(np.mean([r["psr"] for r in rows]) * 100),
                "Mean Lat (ms)": float(np.mean([r["mean_latency_ms"] for r in rows])),
                "P95 Lat (ms)": float(np.mean([r["p95_latency_ms"] for r in rows])),
                "Failed": int(np.mean([r["failed"] for r in rows])),
                "Recovery Lag (txn)": float(np.mean([r["recovery_lag_txn"] for r in rows])),
                "Regret": float(np.mean([r["cumulative_regret"] for r in rows])),
            }
    return aggregated


# ── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.title("💳 ORBIT")
st.sidebar.caption("Payment Routing Dashboard")
st.sidebar.markdown("---")

result_files = find_result_files()
results_json = find_results_json()

with st.sidebar.expander(f"🔍 Found {len(result_files)} result files", expanded=False):
    for f in result_files:
        st.text(f"  {f.relative_to(PROJECT_ROOT)}")
    st.text(f"results.json: {'✅ ' + str(results_json.relative_to(PROJECT_ROOT)) if results_json else '❌ not found'}")

source_options = ["📂 Auto-detect (parse .txt/.md)"] 
if results_json:
    source_options.append("📊 results.json (multi-seed)")
source_options.append("🚀 Run new simulation")

source = st.sidebar.radio("Data Source", source_options)

data = None
run_label = ""
source_file = ""

if source == "📂 Auto-detect (parse .txt/.md)":
    if not result_files:
        st.error("No result files found. Upload one below or run a simulation.")
        uploaded = st.file_uploader("Upload a .txt or .md results file", type=["txt", "md"])
        if uploaded:
            tmp = PROJECT_ROOT / f"_uploaded_{uploaded.name}"
            tmp.write_bytes(uploaded.getvalue())
            runs = parse_file(tmp)
            if runs:
                st.session_state["picked_run"] = runs[-1]
                data = runs[-1]
    else:
        picked_file = st.sidebar.selectbox(
            "Result file",
            options=[f.relative_to(PROJECT_ROOT).as_posix() for f in result_files],
        )
        actual = next(f for f in result_files if f.relative_to(PROJECT_ROOT).as_posix() == picked_file)
        runs = parse_file(actual)
        if runs:
            if len(runs) > 1:
                labels = [f"{r['label']} ({r['source_file']})" for r in runs]
                idx = st.sidebar.selectbox("Run within file", range(len(runs)),
                                            format_func=lambda i: labels[i],
                                            index=len(runs) - 1)
                data = runs[idx]
            else:
                data = runs[0]
            run_label = data["label"]
            source_file = data["source_file"]
        else:
            st.error(f"Could not parse any runs from {picked_file}")

elif source == "📊 results.json (multi-seed)":
    aggregated = load_json(results_json)
    if not aggregated:
        st.error("results.json is empty.")
    else:
        horizons = sorted(aggregated.keys(), key=lambda x: (x is None, x))
        picked = st.sidebar.selectbox("Horizon", horizons,
                                        format_func=lambda h: f"{h}s" if h else "unknown",
                                        index=len(horizons) - 1)
        data = {
            "label": f"{picked}s (avg across seeds)",
            "horizon": picked,
            "overall": aggregated[picked],
            "per_rail": {},
        }
        run_label = data["label"]
        source_file = "results.json"

elif source == "🚀 Run new simulation":
    st.sidebar.markdown("### Run Simulation")
    seconds = st.sidebar.number_input("Evaluation seconds", min_value=10, max_value=500000, value=200, step=100)
    warmup = st.sidebar.number_input("Warmup seconds", min_value=0, max_value=10000, value=100, step=50)
    seed = st.sidebar.number_input("Random seed", min_value=0, max_value=99999, value=42, step=1)
    save_file = st.sidebar.checkbox("Save output to .md file", value=True)

    if st.sidebar.button("▶️ Start main.py", type="primary"):
        with st.spinner(f"Running {seconds}s horizon (warmup {warmup}s, seed {seed})..."):
            script = (
                f"import sys; sys.path.insert(0, {str(PROJECT_ROOT)!r}); "
                f"import main; main.WARMUP_SECONDS = {warmup}; "
                f"main.EVALUATION_SECONDS = {seconds}; "
                f"main.run_experiment(seed={seed})"
            )
            try:
                proc = subprocess.run(
                    [sys.executable, "-c", script],
                    capture_output=True, text=True, timeout=7200,
                    cwd=str(PROJECT_ROOT),
                )
                if proc.returncode != 0:
                    st.error("Simulation failed:")
                    st.code(proc.stderr[-3000:])
                    st.stop()

                out_path = PROJECT_ROOT / f"results_{seconds}s_seed{seed}.md"
                if save_file:
                    out_path.write_text(proc.stdout, encoding="utf-8")

                parsed = parse_file(out_path) if save_file else []
                if parsed:
                    st.session_state["live_run"] = parsed[-1]
                    st.success(f"Done! Saved to {out_path.name}")
                else:
                    st.warning("Finished, but no Markdown table was parsed from stdout.")
                with st.expander("Raw terminal output"):
                    st.code(proc.stdout[-4000:])
            except subprocess.TimeoutExpired:
                st.error("Timed out after 2 hours.")
            except Exception as e:
                st.error(f"Error: {e}")

    if "live_run" in st.session_state:
        data = st.session_state["live_run"]
        run_label = data["label"]
        source_file = data["source_file"]
    else:
        st.info("Configure your custom runtime and seed in the sidebar, then click **▶️ Start main.py**.")
        st.stop()

# ── Render ───────────────────────────────────────────────────────────────────
st.title("💳 ORBIT Payment Routing Dashboard")
st.caption(f"Joint Rail-Gateway Contextual Bandit Benchmark · {run_label} · source: {source_file}")

if not data or not data["overall"]:
    st.warning("No data loaded. Select a source above.")
    st.stop()

overall = data["overall"]
sorted_names = [r for r in ROUTER_ORDER if r in overall] + \
               [r for r in overall if r not in ROUTER_ORDER]


# ── Metric cards ─────────────────────────────────────────────────────────────
st.markdown("### 📊 At a Glance")
best_psr = max(overall, key=lambda k: overall[k]["PSR"])
best_lat = min(overall, key=lambda k: overall[k]["Mean Lat (ms)"])
best_reg = min(overall, key=lambda k: overall[k]["Regret"])
total_txns = next(iter(overall.values()))["Txns"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("🏆 Best PSR", f"{overall[best_psr]['PSR']:.2f}%", best_psr)
c2.metric("⚡ Lowest Latency", f"{overall[best_lat]['Mean Lat (ms)']:.0f} ms", best_lat)
c3.metric("📉 Lowest Regret", f"{overall[best_reg]['Regret']:,.0f}", best_reg)
c4.metric("🔢 Transactions", f"{total_txns:,}", "per router")


# ── Table ────────────────────────────────────────────────────────────────────
st.markdown("### 📋 Router Comparison")
df = pd.DataFrame(overall).T.loc[sorted_names]

st.dataframe(
    df.style.format({
        "Txns": "{:,}",
        "PSR": "{:.2f}%",
        "Mean Lat (ms)": "{:.2f}",
        "P95 Lat (ms)": "{:.2f}",
        "Failed": "{:,}",
        "Recovery Lag (txn)": "{:.0f}",
        "Regret": "{:,.0f}",
    })
    .background_gradient(subset=["PSR"], cmap="Greens")
    .background_gradient(subset=["Mean Lat (ms)"], cmap="RdYlGn_r")
    .background_gradient(subset=["Regret"], cmap="RdYlGn_r"),
    width='stretch',
    height=280,
)


# ── Charts ───────────────────────────────────────────────────────────────────
st.markdown("### 📈 Visualizations")
col1, col2 = st.columns(2)

def color_for(name):
    if "Joint" in name:    return "#d94a4a"
    if "Sequential" in name: return "#3b7dd8"
    return "#888888"

with col1:
    st.markdown("**Payment Success Rate**")
    fig, ax = plt.subplots(figsize=(6, 3.8))
    names, vals, cols = [], [], []
    for n in sorted_names:
        names.append(n); vals.append(overall[n]["PSR"]); cols.append(color_for(n))
    bars = ax.barh(names, vals, color=cols, edgecolor="black", linewidth=0.5)
    for b, v in zip(bars, vals):
        ax.text(v + 0.3, b.get_y() + b.get_height() / 2, f"{v:.2f}",
                va="center", fontsize=9)
    ax.set_xlabel("PSR (%)")
    ax.set_xlim(0, 100)
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig); plt.close()

with col2:
    st.markdown("**PSR vs Mean Latency (Pareto)**")
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for n in sorted_names:
        p, l = overall[n]["PSR"], overall[n]["Mean Lat (ms)"]
        ax.scatter(l, p, s=150, color=color_for(n), edgecolor="black", zorder=3)
        ax.annotate(n, (l, p), xytext=(6, 6), textcoords="offset points", fontsize=8)
    ax.set_xlabel("Mean Latency (ms, log)")
    ax.set_ylabel("PSR (%)")
    ax.set_xscale("log")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig); plt.close()


# ── Per-rail ────────────────────────────────────────────────────────────────
if data.get("per_rail"):
    st.markdown("### 🛤️ Per-Rail PSR")
    rails = sorted(data["per_rail"].keys())
    cols = st.columns(min(len(rails), 3))
    for i, rail in enumerate(rails):
        with cols[i % len(cols)]:
            st.markdown(f"**{rail}**")
            rdf = pd.DataFrame(data["per_rail"][rail]).T
            rdf = rdf.loc[[n for n in sorted_names if n in rdf.index]]
            st.dataframe(
                rdf.style.format({"Txns": "{:,}", "PSR": "{:.2f}%"})
                        .background_gradient(subset=["PSR"], cmap="Greens"),
                height=190, width='stretch',
            )


# ── Heatmap ─────────────────────────────────────────────────────────────────
if HAS_CONFIG:
    st.markdown("### 🔥 Gateway × Rail Heterogeneity")
    gateways = list(PAYMENT_GATEWAY_CONFIGURATIONS.keys())
    rails = list(RAIL_DISTRIBUTION.keys())
    matrix = np.array([
        [min(1.0, PAYMENT_GATEWAY_CONFIGURATIONS[g].success_rate *
             PAYMENT_GATEWAY_CONFIGURATIONS[g].rail_success_modifiers.get(r, 1.0))
         for r in rails] for g in gateways
    ])
    fig, ax = plt.subplots(figsize=(10, 4))
    im = ax.imshow(matrix, cmap="RdYlGn", vmin=0.90, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(rails))); ax.set_xticklabels(rails, rotation=45, ha="right")
    ax.set_yticks(range(len(gateways))); ax.set_yticklabels(gateways)
    plt.colorbar(im, label="Effective Success Rate")
    plt.title("Gateway × Rail Success Rate Matrix")
    plt.tight_layout()
    st.pyplot(fig); plt.close()


st.markdown("---")
st.caption("ORBIT · MIT-WPU Capstone · Advay Shinde · Satyajeet Dhakne · Shivani Anil · Guide: Dr. Rashmi Phalnikar")