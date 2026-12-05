"""Draw the four-question map for the introduction, independently of the worked example."""
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


out = Path(__file__).resolve().parents[1] / "paper/figures/introduction_workflow"
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
width, height = 468, 197  # points at manuscript width
fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")
ax = fig.add_axes((0, 0, 1, 1), xlim=(0, width), ylim=(height, 0))
ax.set_axis_off()
ink, muted, teal, rust = "#1F3037", "#46585A", "#16626A", "#90472E"


def text(x, y, value, size, color=ink, *, serif=False, bold=False, align="left"):
    ax.text(x, y, value, va="center", ha=align, color=color, fontsize=size,
            family="DejaVu Serif" if serif else "DejaVu Sans", weight="bold" if bold else "normal")


def question(x, y, w, tag, title, lines, color, *, highlight=False):
    if highlight:
        ax.add_patch(Rectangle((x, y), w, 75, ec="none", fc="#EDF4F2"))
    ax.plot([x, x+w], [y, y], color=color, lw=1.5, solid_capstyle="butt")
    text(x+7, y+12, tag, 8.3, color, bold=True)
    text(x+7, y+30, title, 12.6, serif=True)
    for i, line in enumerate(lines):
        text(x+7, y+47+11*i, line, 8.5)


def arrow(start, end, color, *, guide=False):
    ax.annotate("", end, start, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.1,
                linestyle=(0, (2.5, 2)) if guide else "-", mutation_scale=8, shrinkA=0, shrinkB=0))


question(3, 5, 165, "Q1   /   Data01", "Call structure",
         ["Compare pitch, spectral energy and", "rhythm across the three call types."], teal)
question(278, 5, 187, "Q2   /   Data03-11", "Signal propagation",
         ["Track how closely each call resembles its", "reference recording as distance increases."], teal)
question(3, 119, 165, "Q3   /   Data02", "Playback responses",
         ["Compare head raising, calling and", "approach after paired natural-call", "and control playbacks."], rust)
question(278, 119, 187, "Q4   /   Synthesis", "Effective contact range",
         ["Estimate contact range and test how it", "changes under signal loss or stricter", "communication criteria."], ink, highlight=True)

# Only the dashed edge guides feature selection; the two solid edges carry model outputs.
arrow((173, 46), (271, 46), teal, guide=True)
text(222, 34, "Choice of acoustic cues", 8.0, teal, align="center")
arrow((306, 73), (306, 116), teal)
text(315, 94, "Acoustic fidelity by distance", 8.0, teal)
arrow((173, 160), (271, 160), rust)
text(222, 139, "Group outcome", 8.0, rust, align="center")
text(222, 149, "probabilities", 8.0, rust, align="center")

fig.savefig(out.with_suffix(".pdf"), metadata={"Title": "How the four research questions connect", "CreationDate": None})
fig.savefig(out.with_suffix(".png"), dpi=220)
plt.close(fig)
