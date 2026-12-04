import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# --- 1. Convergence Data (10,000s Horizon) ---
horizons = [200, 400, 800, 1000, 10000]
psr_seq   = [74.73, 79.16, 83.80, 85.22, 92.70]
psr_joint = [65.69, 72.81, 80.37, 82.65, 95.16]
psr_rf    = [92.84, 93.42, 94.24, 94.43, 95.32]

fig, ax = plt.subplots(figsize=(6, 3.8))
ax.plot(horizons, psr_seq, marker="o", linewidth=2, label="LinUCB Sequential", color="#3b7dd8")
ax.plot(horizons, psr_joint, marker="s", linewidth=2, label="LinUCB Joint", color="#c94a3b")
ax.plot(horizons, psr_rf, marker="^", linewidth=1.5, linestyle="--", label="RF Batch", color="#888888")
ax.fill_between(horizons, psr_seq, psr_joint, where=[j < s for j, s in zip(psr_joint, psr_seq)],
                alpha=0.12, color="gray", interpolate=True, label="Joint behind")
ax.set_xscale("log")
ax.set_xticks(horizons)
ax.set_xticklabels(["200", "400", "800", "1k", "10k"])
ax.set_xlabel("Evaluation horizon (simulation seconds, log scale)")
ax.set_ylabel("Payment Success Rate (%)")
ax.set_ylim(60, 100)
ax.legend(loc="lower right", fontsize=9)
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("fig_convergence.pdf", dpi=150)
plt.close()

# --- 2. Heatmap (Gateway x Rail) ---
gateways = ["Gateway01", "Gateway02", "Gateway03", "Gateway04", "Gateway05", "Gateway06"]
rails = ["UPI", "CARDS", "NETBANKING", "IMPS", "WALLETS", "BNPL_EMI"]
modifiers = np.array([
    [1.00, 0.94, 0.93, 0.97, 0.99, 0.95],
    [0.96, 1.00, 0.95, 0.97, 0.98, 0.99],
    [0.98, 0.95, 0.99, 0.96, 0.97, 0.96],
    [0.97, 0.97, 0.98, 0.97, 0.96, 0.97],
    [0.97, 0.98, 0.92, 1.00, 0.99, 0.98],
    [0.98, 0.96, 0.94, 0.95, 0.98, 0.97]
])
fig, ax = plt.subplots(figsize=(6, 3.5))
im = ax.imshow(modifiers, cmap="RdYlGn", vmin=0.90, vmax=1.0, aspect="auto")
ax.set_xticks(range(len(rails)))
ax.set_xticklabels(rails, rotation=45, ha="right")
ax.set_yticks(range(len(gateways)))
ax.set_yticklabels(gateways)
plt.colorbar(im, label="Effective Success Rate Modifier")
plt.title("Gateway × Rail Heterogeneity")
plt.tight_layout()
plt.savefig("fig_heatmap.pdf", dpi=150)
plt.close()

# --- 3. Overall PSR Bar Chart ---
routers = ["Static", "Circuit\nBreaker", "RF\nBatch", "LinUCB\nSeq", "LinUCB\nJoint"]
psr = [93.47, 94.86, 95.32, 92.70, 95.16]
colors = ["#888", "#888", "#888", "#3b7dd8", "#c94a3b"]
fig, ax = plt.subplots(figsize=(6, 3.5))
bars = ax.bar(routers, psr, color=colors, edgecolor="black")
for bar, v in zip(bars, psr):
    ax.text(bar.get_x() + bar.get_width()/2, v + 0.2, f"{v:.1f}", ha="center", fontsize=9)
ax.set_ylabel("Payment Success Rate (%)")
ax.set_ylim(90, 100)
plt.tight_layout()
plt.savefig("fig_bar.pdf", dpi=150)
plt.close()

# --- 4. Pareto Scatter ---
psr_vals = [93.47, 94.86, 95.32, 92.70, 95.16]
lat_vals = [1105, 820, 3249, 4220, 748]
fig, ax = plt.subplots(figsize=(6, 3.5))
for r, p, l, c in zip(routers, psr_vals, lat_vals, colors):
    ax.scatter(l, p, s=120, color=c, edgecolor="black", zorder=3)
    ax.annotate(r.replace('\n', ' '), (l, p), xytext=(5, 5), textcoords="offset points", fontsize=8)
ax.set_xlabel("Mean Latency (ms)")
ax.set_ylabel("Payment Success Rate (%)")
ax.set_xscale("log")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("fig_pareto.pdf", dpi=150)
plt.close()

print("All 4 figures generated successfully.")