"""Illustrate the two inputs to the contact radius with one baseline flat call."""
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from scipy.special import softmax

root = Path(__file__).resolve().parents[1]
out = root / "paper/figures/analysis_workflow"
q2, q3, q4 = [json.loads((root / "results" / p / "frozen_numbers.json").read_bytes())
              for p in ("Q2", "Q3/behavior_combinations", "Q4")]
row = next(r for r in q4["scenarios"] if (r["call"], r["loss"], r["t"]) == ("flat", 0, .50))
a, scale, shape = q2["model_fits"]["flat"]["hill"]["params"]
dist = np.linspace(*q4["measured_domain"], 250)
fidelity = a / (1 + (dist / scale)**shape)

# Match Q4's reference group and observed context mix, not just commuting trials.
assert q3["features"] == ["control", "flat", "mod", "tv", "searching", "after", "(Distance-80)/50", "log2(Npenguins/8)"]
assert q3["outcomes"] == ["none", "H", "V", "HV", "any_A"]
contexts = q4["contexts"]
X = [[0, 1, 0, 0, c == "searching", c == "after", (q4['ref_m']-80)/50,
      np.log2(q4['group_size']/8)] for c in contexts]
probs = np.array(list(contexts.values())) @ softmax(np.array(X) @ np.transpose(q3["coefficients"])
                                                     + q3["intercepts"], axis=1)
assert np.isclose(probs.sum(), 1) and np.isclose(probs @ q4["weights"]["contact"], row["utility"])
r = row["index_radius_m"]
assert np.isclose(a / (1 + (r/scale)**shape), max(row['t'], q4['criterion']/row['utility']))

W, H = 468, 248
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
fig = plt.figure(figsize=(W/72, H/72), facecolor="white")
ax = fig.add_axes((0, 0, 1, 1), xlim=(0, W), ylim=(H, 0))
ax.set_axis_off()
ink, muted, blue, rust = "#1F3037", "#46585A", "#16626A", "#90472E"


def text(x, y, s, size=8.5, color=ink, *, serif=False, bold=False, align="left"):
    ax.text(x, y, s, va="center", ha=align, color=color, fontsize=size,
            family="DejaVu Serif" if serif else "DejaVu Sans", weight="bold" if bold else "normal")


def axes_at(x, y, w, h):
    return fig.add_axes((x/W, (H-y-h)/H, w/W, h/H))


for x, color, label, title in [(8, blue, "Q1 + Q2   /   Data01, Data03-11", "How well does a call carry?"),
                               (248, rust, "Q3   /   Data02", "How does a group respond?")]:
    ax.plot([x, x+210], [4, 4], color=color, lw=1.5)
    text(x, 15, label, 8, color, bold=True)
    text(x, 34, title, 13.2, serif=True)
text(8, 52, "Q1 identifies call features; Q2 tracks how")
text(8, 64, "closely the signal matches its 1 m reference.")
text(248, 52, "Matched playbacks compare natural calls with")
text(248, 64, "controls using five group responses, including none.", 8.3)

text(8, 85, "Flat call: fitted fidelity", 8.6, blue, bold=True)
text(248, 85, "Flat call: fitted group outcomes", 8.6, rust, bold=True)
line = axes_at(26, 98, 183, 41)
line.plot(dist, fidelity, color=blue, lw=1.8)
line.set(xlim=(dist[0],dist[-1]), ylim=(0,1), xticks=[4,128,256], yticks=[0,.5,1],
         yticklabels=["0", "0.5", "1"])
line.tick_params(axis="both", length=2, width=.6, colors=muted, pad=2, labelsize=7.6)
line.spines[["right", "top"]].set_visible(False)
for spine in (line.spines["left"], line.spines["bottom"]):
    spine.set(color="#89999A", linewidth=.6)
line.axhline(.5, color="#BCC8C8", lw=.6, linestyle=":", zorder=0)
text(118, 163, "Distance from source (m)", 7.8, muted, align="center")

labels = ["No response", "Head raise only", "Call only", "Head raise + call", "Any approach"]
for i, (label, p) in enumerate(zip(labels, probs)):
    y = 98 + 12*i
    text(248, y, label, 7.9)
    ax.add_patch(Rectangle((327, y-2.8), 224*p, 5.6, fc=rust, ec="none"))
    text(330 + 224*p, y, f"{p:.0%}", 7.8, muted)
text(248, 163, f"{q4['group_size']} birds at {q4['ref_m']} m; observed mix of contexts", 7.8, muted)

# Both branches enter the same decision; neither branch feeds the other.
for x in (113, 353):
    ax.plot([x, x, 233], [175, 181, 181], color="#63787B", lw=.9)
ax.annotate("", (233, 190), (233, 181), arrowprops=dict(arrowstyle="-|>", color=muted,
            lw=.9, mutation_scale=7, shrinkA=0, shrinkB=0))
ax.add_patch(Rectangle((4,192), 460, 54, fc="#EFF4F3", ec="none"))
text(13, 205, "Q4   /   Effective contact radius", 10.1, bold=True)
text(13, 222, r"Contact score = fidelity $\times$ weighted behavioural response.")
text(13, 234, rf"Farthest distance with fidelity $\geq$ {row['t']:.2f} and score $\geq$ {q4['criterion']:.2f}.")
ax.plot([325,325], [200,238], color="#ADBBB9", lw=.7)
text(390, 212, f"{r:.0f} m", 18, blue, serif=True, align="center")
text(390, 232, "No added fidelity loss", 8.1, muted, align="center")

fig.savefig(out.with_suffix(".pdf"), metadata={"Title": "From acoustic fidelity and group behaviour to contact radius",
                                              "CreationDate": None})
fig.savefig(out.with_suffix(".png"), dpi=220)
plt.close(fig)
