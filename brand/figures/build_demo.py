# SPDX-License-Identifier: Apache-2.0
"""Draw figures/demo.png: an example of the chart style, with invented data.

Usage, from the repository root (needs matplotlib 3.8 or later, which brings fontTools with it):
    python -P brand/figures/build_demo.py <output.png> [<Archivo variable font file>]

Without the font file the chart uses Arial. Measured is a solid black line, simulated a dashed grey
one, and a limit a thin black line with its name on it. Gold is only the marker of a limit that was
passed, with words beside it.
"""
import math
import os
import sys
import tempfile

sys.dont_write_bytecode = True
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402
from fontTools.varLib import instancer  # noqa: E402
from matplotlib import font_manager  # noqa: E402

GOLD, GREY = "#F2B600", "#444444"
LIMIT = 85


def add_regular(path, folder):
    """Cut the Regular weight out of the variable font: by itself, matplotlib takes the SemiBold."""
    font = instancer.instantiateVariableFont(TTFont(path), {"wght": 400, "wdth": 100})
    names = font["name"]
    names.names = [n for n in names.names if n.nameID not in (16, 17)]
    for number, words in ((1, "Archivo"), (2, "Regular"), (4, "Archivo Regular")):
        names.setName(words, number, 3, 1, 0x409)
    cut = os.path.join(folder, "Archivo-Regular.ttf")
    font.save(cut)
    font_manager.fontManager.addfont(cut)


def draw(output):
    t = list(range(0, 61))
    simulated = [25 + 51 * (1 - math.exp(-m / 13)) for m in t]
    measured = [25 + 44 * (1 - math.exp(-m / 14.5)) + 0.7 * math.sin(m * 1.7) * math.sin(m * 0.43) for m in t]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    fig.subplots_adjust(left=0.085, right=0.8, top=0.86, bottom=0.135)
    ax.plot(t, measured)
    ax.plot(t, simulated)
    ax.axhline(LIMIT, color="black", linewidth=0.8)
    ax.text(0.6, LIMIT + 1.2, f"Limit, {LIMIT} °C", va="bottom")
    ax.text(61, measured[-1], "Measured", va="center")
    ax.text(61, simulated[-1], "Simulated", va="center", color=GREY)
    ax.plot([62.2], [LIMIT], marker="s", markersize=8, color=GOLD, linestyle="none", clip_on=False)
    ax.text(64, LIMIT, "Test passed", va="center")
    ax.set(xlim=(0, 60), ylim=(20, 95), xlabel="Time in minutes", ylabel="Temperature in °C",
           title="Example with invented data: a module warms up")
    fig.savefig(output, metadata={"Software": None, "Title": "Pactolus Microelectronics example chart, invented data"})


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    plt.style.use(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pactolus.mplstyle"))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        if len(sys.argv) > 2:
            add_regular(sys.argv[2], folder)
        draw(sys.argv[1])


if __name__ == "__main__":
    main()
