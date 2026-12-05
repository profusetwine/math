"""Draw the four-question map for the introduction, independently of the worked example."""
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, PathPatch, Rectangle
from matplotlib.path import Path as Curve
from matplotlib.transforms import Affine2D


out = Path(__file__).resolve().parents[1] / "paper/figures/introduction_workflow"
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
width, height = 468, 251  # points at manuscript width
fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")
ax = fig.add_axes((0, 0, 1, 1), xlim=(0, width), ylim=(height, 0))
ax.set_axis_off()
ink, muted, teal, rust = "#19353A", "#425C5C", "#17636A", "#90462E"


def text(x, y, value, size, color=ink, *, serif=False, bold=False, align="left"):
    ax.text(x, y, value, va="center", ha=align, color=color, fontsize=size,
            family="DejaVu Serif" if serif else "DejaVu Sans", weight="bold" if bold else "normal")


def shape(points, codes, fill, *, trans=None, edge="none", lw=.6):
    ax.add_patch(PathPatch(Curve(points, codes), facecolor=fill, edgecolor=edge, lw=lw,
                           transform=trans if trans is not None else ax.transData))


M, L, C, Z = Curve.MOVETO, Curve.LINETO, Curve.CURVE4, Curve.CLOSEPOLY


def penguin(x, y, scale, facing=1):
    # Side view at the waterline; all birds belong to the schematic, not to an observed trial.
    tr = Affine2D().scale(facing*scale, scale).translate(x, y) + ax.transData
    dark = "#233E43"
    shape([(-37,0),(-29,-3),(-17,-8),(-9,-7),(-1,-8),(1,-12),(2,-19),
           (3,-28),(10,-32),(17,-29),(20,-28),(22,-26),(22,-24),
           (35,-20),(24,-19),(21,-17),(18,-13),(16,-7),(18,0),(-37,0)],
          [M]+[C]*12+[L]*3+[C]*3+[Z], dark, trans=tr)
    shape([(3,-3),(7,-11),(4,-18),(7,-22),(10,-27),(15,-28),(20,-24),
           (14,-26),(11,-24),(10,-20),(8,-16),(11,-14),(13,-15),
           (16,-15),(19,-18),(21,-20),(18,-13),(15,-6),(18,0),(6,0),(3,-3)],
          [M]+[C]*18+[L,Z], "#FBFAF1", trans=tr)
    shape([(-25,-1),(-17,-4),(-10,-5),(-3,-4),(-12,-2),(-17,-1),(-25,-1)],
          [M]+[C]*6, "#547073", trans=tr)
    ax.add_patch(Circle((17,-23), .95, fc="#F8F5E9", ec="none", transform=tr))
    ax.add_patch(Circle((17.15,-23), .44, fc=dark, ec="none", transform=tr))


def question(x, tag, title, lines, color):
    ax.plot([x,x+144], [77,77], color=color, lw=1.5, solid_capstyle="butt")
    text(x+2, 89, tag, 8.1, color, bold=True)
    text(x+2, 108, title, 12.4, serif=True)
    for i, line in enumerate(lines):
        text(x+2, 126+i*10.6, line, 8.1)


def arrow(start, end, color):
    ax.annotate("", end, start, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.1,
                mutation_scale=8, shrinkA=0, shrinkB=0))


ax.add_patch(Rectangle((4,2), 460,67, fc="#F2F7F5", ec="none"))
text(68, 13, "Calling bird", 8.8, muted, serif=True, align="center")
text(235, 13, "Airborne sound", 8.8, muted, serif=True, align="center")
text(392, 13, "Nearby group", 8.8, muted, serif=True, align="center")
penguin(66,57,1.08)
penguin(416,50,.72,-1)
penguin(377,56,.96,-1)
for x, w, h in [(109,7,10),(114,10,16),(120,13,22)]:
    ax.add_patch(Arc((x,36), w,h, theta1=-60,theta2=60,ec=teal,lw=1))
ax.plot([135,327], [36,36], color="#689496", lw=.7, dashes=(2,3))
arrow((327,36),(338,36),"#689496")
sea = [(4,57),(29,54),(46,58),(67,56),(88,55),(105,58),(132,56),
       (181,53),(217,58),(254,55),(295,52),(325,58),(356,55),
       (379,53),(395,58),(419,54),(437,51),(449,55),(464,53)]
shape(sea+[(464,69),(4,69),(4,57)], [M]+[C]*18+[L,L,Z], "#D8E9E5")
shape(sea, [M]+[C]*18, "none", edge="#7DA6A1", lw=.65)
for x,y,s in [(20,62,18),(73,61,24),(126,63,12),(286,61,20),(359,62,19),(411,60,26)]:
    shape([(x,y),(x+s*.3,y-1.6),(x+s*.7,y+1),(x+s,y-.5)], [M,C,C,C], "none", edge="#99B7B3", lw=.55)

question(4, "Q1   /   Data01", "Call structure",
         ["Compare pitch, energy and rhythm.", "Test whether these features identify", "flat, modulated and two-voice calls."], teal)
question(162, "Q2   /   Data03-11", "Signal propagation",
         ["Compare spectrograms, spectra and", "envelopes with a reference call.", "Fit a Hill curve to fidelity at distance."], teal)
question(320, "Q3   /   Data02", "Playback responses",
         ["Pair natural calls with controls.", "Model head raising, calling and", "approach as group outcomes."], rust)

# The return arrow carries guidance only; the two downward arrows carry fitted quantities.
ax.plot([63,63,177,177], [157,174,174,162], color=teal, lw=.9, dashes=(2.8,2))
arrow((177,162),(177,156),teal)
text(119,184,"Guides cue selection",8,teal,align="center")
for x,label,color in [(248,"Fidelity by distance",teal),(392,"Group outcome probabilities",rust)]:
    ax.plot([x,x], [157,165], lw=.9, color=color)
    text(x,172,label,8.2,color,bold=True,align="center")
    arrow((x,179),(x,194),color)

ax.add_patch(Rectangle((4,196),460,52,fc="#ECF3EF",ec="none"))
ax.add_patch(Rectangle((4,196),3,52,fc=ink,ec="none"))
text(15,205,"Q4   /   Synthesis",8.2,ink,bold=True)
text(15,222,"Contact range and",12.6,serif=True)
text(15,237,"conservation",12.6,serif=True)
ax.plot([163,163],[204,240],color="#ADC2B9",lw=.8)
text(175,211,"Estimate effective contact range under signal loss and different",8.5)
text(175,224,"recognition thresholds. Use these scenarios to guide vessel",8.5)
text(175,237,"management in penguin foraging areas.",8.5)

fig.savefig(out.with_suffix(".pdf"), metadata={"Title": "How the four research questions connect", "CreationDate": None})
fig.savefig(out.with_suffix(".png"), dpi=220)
plt.close(fig)
