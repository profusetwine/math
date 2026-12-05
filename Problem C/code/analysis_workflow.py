"""Draw the manuscript's analysis map; no models are refitted here."""
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


out = Path(__file__).resolve().parents[1] / "paper" / "figures" / "analysis_workflow"
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
width, height = 468, 271  # manuscript-width artwork; coordinates in points
fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")
ax = fig.add_axes((0, 0, 1, 1), xlim=(0, width), ylim=(height, 0))
ax.set_axis_off()
ink, muted, teal = "#172C31", "#405459", "#205E61"


def text(x, y, s, size=8.6, *, bold=False, color=ink, italic=False):
    ax.text(x, y, s, fontsize=size, va="center", color=color,
            weight="bold" if bold else "normal", style="italic" if italic else "normal")


def panel(x, y, w, h, label, title, *, integrated=False):
    ax.add_patch(Rectangle((x, y), w, h, linewidth=.85,
                           facecolor="#EEF5F4" if integrated else "white",
                           edgecolor=teal if integrated else "#728487"))
    text(x + 9, y + 13, label, 8.6, bold=True, color=teal)
    text(x + 30, y + 13, title, 10.1, bold=True)


def arrow(x, start, end, label, *, guidance=False):
    ax.annotate("", (x, end), (x, start), arrowprops=dict(
        arrowstyle="-|>", color=muted, lw=.95 if guidance else 1.15,
        linestyle=(0, (2, 2)) if guidance else "-", mutation_scale=7,
        shrinkA=0, shrinkB=0))
    text(x + 7, (start + end) / 2, label, 8.2, color=muted, italic=guidance)


panel(2, 2, 224, 59, "Q1", "How do call types differ?")
text(11, 30, "Data01  |  Sea-surface calls", color=teal)
text(11, 47, "Compare pitch, spectral energy and rhythm.")
arrow(29, 62, 86, "Guides the choice of acoustic cues", guidance=True)

panel(2, 87, 224, 74, "Q2", "What survives at a distance?")
text(11, 115, "Data03-11  |  Propagation correlations", color=teal)
text(11, 132, "Compare spectrograms, spectra and amplitude")
text(11, 145, "envelopes with the 1 m reference; fit decay.")

panel(236, 2, 230, 159, "Q3", "How do groups respond?")
text(245, 30, "Data02  |  Paired playback trials", color=teal)
text(245, 46, "Compare natural calls with matched controls:")
text(245, 58, "head raising, calling and approach.")
text(245, 77, "Secondary check: can Q2 fidelity replace call")
text(245, 89, "type and distance in natural-call trials?")
ax.plot([245, 457], [102, 102], color="#B4C0C0", lw=.6)
text(245, 116, "Model used in Q4", 8.4, bold=True, color=muted)
text(245, 131, "Estimate five outcome probabilities by stimulus,")
text(245, 144, "context, distance and group size.")

arrow(29, 162, 188, "Fitted fidelity by type and distance")
arrow(263, 162, 188, "Group outcome probabilities")

panel(2, 189, 464, 80, "Q4", "How far can calls sustain contact?", integrated=True)
text(11, 219, "Multiply fidelity after loss by the weighted behavioural score at a fixed distance (80 m).")
text(11, 235, "Contact radius: farthest distance meeting both the fidelity and contact-score criteria.")
text(11, 253, "Scenarios: vary fidelity loss and the recognition criterion; project group responses.")

fig.savefig(out.with_suffix(".pdf"), metadata={"Title": "From call structure to effective contact distance",
                                              "CreationDate": None})
fig.savefig(out.with_suffix(".png"), dpi=220)
plt.close(fig)
