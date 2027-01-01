# SPDX-License-Identifier: Apache-2.0
"""Install the brand typeface, Archivo, into VectorCraft.

Usage:
    python -I brand/tools/install_fonts.py <folder>

Download "Archivo[wdth,wght].ttf" first, from Google Fonts' repository (SIL Open Font License 1.1):
    https://github.com/google/fonts/tree/main/ofl/archivo
<folder> is the folder that holds it. VectorCraft copies the file into its own Fonts folder, and never
replaces one that is there. Delete it from that folder to uninstall. Does nothing when VectorCraft
already has the four weights. Exits 1 when one is still missing.
"""
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vcdriver import VC  # noqa: E402

FAMILY, STYLES = "Archivo", ("Regular", "Medium", "SemiBold", "Bold")


def missing(vc):
    """The weights VectorCraft doesn't have. It matches names loosely, so compare the name it answers."""
    try:
        info = vc.cmd("text.fontList", family=FAMILY)
    except RuntimeError:
        return list(STYLES)
    have = info.get("styles", []) if info.get("family", "").lower() == FAMILY.lower() else []
    return [s for s in STYLES if s not in have]


def main():
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[1])
    with VC(folder) as vc:
        need = missing(vc)
        if need:
            vc.cmd("text.findFontFiles", folder=folder, fonts=[{"family": FAMILY, "style": s} for s in need])
            for _ in range(60):
                state = vc.cmd("text.findFontFiles")
                if state.get("state") != "searching":
                    break
                time.sleep(0.5)
            files = sorted({f for font in state.get("fonts", []) for f in font.get("files", [])})
            if files:
                vc.cmd("text.addFontFiles", files=files)
            need = missing(vc)
        if need:
            sys.exit(f"Still missing: {FAMILY} " + ", ".join(need))
        print(f"{FAMILY}: " + ", ".join(STYLES) + " are ready")


if __name__ == "__main__":
    main()
