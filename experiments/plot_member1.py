"""Member 1 figures for the slides.  Usage (from the repo root):  python experiments/plot_member1.py
Reads runs/exp_*/ and writes PNGs into plots/."""
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2})

# ---------- Figure 1: amount distributions vs. the configured log-normal ----------
tx = pd.read_csv("runs/exp_A_baseline/generated_transactions.csv",
                 usecols=["amount", "transaction_type"])
tx["transaction_type"] = tx["transaction_type"].str.replace("TransactionType.", "", regex=False).str.title()
params = {"Payment": (3.8, 1.2), "Transfer": (5.5, 2.0), "Deposit": (5.3, 1.5), "Withdrawal": (4.8, 0.9)}
bins = np.linspace(0, 6, 91)
xs = np.linspace(0, 6, 400)
fig, axes = plt.subplots(2, 2, figsize=(11, 6.2), sharex=True)
for ax, (name, (mu, sigma)) in zip(axes.flat, params.items()):
    a = tx.loc[(tx["transaction_type"] == name) & (tx["amount"] > 0), "amount"]
    ax.hist(np.log10(a), bins=bins, density=True, color=BLUE, alpha=0.55, linewidth=0, label="Generated (baseline run)")
    m, s = mu / np.log(10), sigma / np.log(10)
    ax.plot(xs, np.exp(-(xs - m) ** 2 / (2 * s ** 2)) / (s * np.sqrt(2 * np.pi)), color=ORANGE, lw=2,
            label="Configured log-normal (Table 4)")
    ax.set_title(f"{name}   median {a.median():,.0f}   mean {a.mean():,.0f}   (theory mean {np.exp(mu + sigma**2/2):,.0f})",
                 fontsize=10.5, loc="left", color=INK)
    ax.set_yticks([]); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xticks(range(0, 7)); ax.set_xticklabels(["1", "10", "100", "1k", "10k", "100k", "1M"])
    ax.axvspan(np.log10(7000), np.log10(9999), color="#000000", alpha=0.06, lw=0)
for ax in axes[1]:
    ax.set_xlabel("Transaction amount (log scale, mixed currencies)")
axes[0, 0].legend(frameon=False, fontsize=9.5, loc="upper right")
axes[1, 0].annotate("grey band: 7,000-9,999\n(just under the 10k reporting threshold)", xy=(3.92, 0.25),
                    xytext=(4.25, 0.36), fontsize=8.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
fig.suptitle("Generated amounts follow the configured log-normal, plus extra mass in the tails", x=0.012, ha="left",
             fontsize=13.5, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig("plots/member1_amount_distributions.png", dpi=200, facecolor="white")

# ---------- Figure 2: what each experiment did to dataset size ----------
labels = {"exp_A_baseline": "A  Baseline (rate 2)", "exp_B_rate_half": "B  Rate 1", "exp_C_rate_double": "C  Rate 4",
          "exp_D_more_transfers": "D  More transfers", "exp_E_no_counter_leakage": "E  No counter-leakage patterns",
          "exp_F_nocap_rate1": "F  Fraud-ratio cap off, rate 1", "exp_G_nocap_rate2": "G  Fraud-ratio cap off, rate 2"}
rows = []
for key, lab in labels.items():
    s = open(f"runs/{key}/summary.txt").read()
    n = int(re.search(r"Transactions: ([\d,]+)", s).group(1).replace(",", ""))
    r = re.search(r"illicit ratio ([\d.]+)%", s).group(1)
    rows.append((lab, n, float(r)))
fig, ax = plt.subplots(figsize=(10, 4.6))
ys = range(len(rows))[::-1]
ax.barh(list(ys), [r[1] for r in rows], height=0.6, color=BLUE)
for y, (lab, n, r) in zip(ys, rows):
    ax.text(n + 15000, y, f"{n:,} transactions   illicit ratio {r:.2f}%", va="center", fontsize=10, color=INK)
ax.set_yticks(list(ys)); ax.set_yticklabels([r[0] for r in rows], color=INK)
ax.set_xlim(0, 2_450_000); ax.set_xticks([])
ax.spines[["top", "right", "bottom"]].set_visible(False); ax.tick_params(left=False)
ax.set_title("The transaction rate only matters once the fraud-ratio cap is switched off", loc="left",
             fontsize=13.5, fontweight="bold", x=-0.33)
fig.tight_layout()
fig.savefig("plots/member1_experiments.png", dpi=200, facecolor="white")
print("Saved plots/member1_amount_distributions.png and plots/member1_experiments.png")
