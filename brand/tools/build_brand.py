# SPDX-License-Identifier: Apache-2.0
"""Build the Pactolus Microelectronics brand kit in VectorCraft, from the locked artwork.

Usage, from the repository root:
    python -I brand/tools/build_brand.py <folder>                  the whole kit
    python -I brand/tools/build_brand.py <folder> --only cards     some steps (see STEPS)
    python -I brand/tools/build_brand.py <folder> --manifest       only write manifest.json again

Keep the folder's path short: VectorCraft writes no file when a path has 260 characters or more.
Build outside the repository, check the result, and copy it into brand/.

Inputs: pactolus_art.py (the locked outlines, colours and inks) and Archivo, installed in
VectorCraft by install_fonts.py. Output: the kit in <folder>, with manifest.json. Side effects:
none outside <folder>. The same inputs and the same VectorCraft give the same SVG files, byte for
byte. Made with VectorCraft 0.25.1. Standard library only.

Every size below is a constant. Change it here, never in an exported file.
"""
import hashlib
import json
import os
import sys
import time

sys.dont_write_bytecode = True                     # no __pycache__ in the kit
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pactolus_art as art  # noqa: E402
from vcdriver import VC, fresh_export  # noqa: E402

NAME = "Pactolus Microelectronics"
TAGLINE = "Open hardware, tested before it is trusted."
TAGLINE_LINES = ("Open hardware,", "tested before", "it is trusted.")
FONT = "Archivo"
CAP = 0.686                                        # height of Archivo's capitals, in em

# ------------------------------------------------------------- sizes
SCREEN_W = 2048                                    # width of the screen masters of full and name
PRINT_MM = {"full": 100, "name": 100, "icon": 30}  # size of the PDF and EPS pages
PNG_LOGO = (512, 1024, 2048, 4096)
PNG_ICON = (64, 128, 256, 512, 1024)
FAVICON_PNG = (32, 48)                             # 16 px has its own drawing, icon-16
APP_ICON = (180, 192, 512)
AVATAR = (500, 1024)

# A test state: a square, a gap, then the words. In em of the words, as on the approved board.
STATE = dict(side=0.875, gap=0.7, line=0.085, cross=0.22, arm=0.13)

# Social cards, 1280 x 640. The text and the logo share one left edge.
CARD = dict(w=1280, h=640, margin=72, full_w=400, name_w=360, title=104, lead=1.05, line=36, line_gap=78)
ORG_CARD_GOLD = False                              # a gold square before the tagline
CARDS = {
    "organisation": None,
    "ddr4-udimm": ("DDR4 UDIMM", "An open reference design for a memory module."),
    "spdr": ("spdr", "A read-only decoder and linter for DDR5 SPD data."),
    "open-fast-profile": ("Open Fast Profile", "One small text file for the fast settings of DDR5 memory."),
    "keyway": ("Keyway", "Firmware that finds and repairs damaged fast settings."),
    "ofp-studio": ("OFP Studio", "See fast memory profiles side by side, and make your own."),
}

# The design guide cover, in the units of the approved board, where the page is 765 wide.
A4 = (595.276, 841.89)                             # points
COVER = dict(
    w=765, margin=66, logo_w=360, logo_y=66,
    right=("Design guide", "Version 2, draft"), right_size=20.9, right_base=(87, 116),
    title=("DDR4", "UDIMM"), title_size=86.9, title_base=(386.2, 473.6),
    line="An open reference design for a memory module.", line_size=27, line_base=538.6,
    rule_top=721.7, rule_step=58.7, rule=1.4, row_base=36.9, row_size=22.5, value_x=249.5,
    rows=(("Capacity", "8 GB or 16 GB"), ("Speed", "Designed for DDR4-3200"), ("Module", "288 pins, 1.2 V"),
          ("Chips", "Eight x8, room for a ninth"), ("Status", "Not yet built")))

# The brand board, 2400 wide. Its left column is the approved board at 1.6 times its size.
BOARD = dict(w=2400, h=1662, margin=60, col=1120, gap=40)


# The profile header, 1280 x 320: the logo and the tagline on one left edge.
HEADER = dict(w=1280, h=320, margin=64, logo_w=400, size=40)

# The website header, in the units of the approved board, where it is 1470 wide.
SITE = dict(
    out_w=1600, w=1470, h=600, margin=72, logo_w=297.5, logo_y=51,
    menu=("Memory", "Tools", "Standard", "Source"), menu_size=25.6, menu_base=79.6, menu_gap=45,
    title_size=78, title_base=533, button="See the DDR4 design", button_size=25.5,
    button_box=(1078, 475.5, 320, 73.5), button_text=(36, 520))

# The module drawing, 840 x 500 as approved, drawn at twice that. A drawing, not a product.
MODULE = dict(
    w=840, h=500, z=2, logo=(135.8, 49.2, 311),
    ground="#E9E9E9", board="#141516", contact="#E2B24C", silk="#F2F2F2", chip="#2A2C2E", mark="#8A8D90",
    pad="#C9A35A", body="#8B8271",
    outline="M76 0L840 0L840 490L95.6 490L87.6 482L87.6 426.4L70 426.4L70 288A24 24 0 0 0 70 240"
            "L70 137.6A17.6 17.6 0 0 0 70 102.4L70 0Z",
    contacts=dict(x=118.8, y=431.2, w=9.6, h=56, step=13.6), chips=(133.4, 156.2, 134, 190, 196.8),
    caps=dict(dx=151, ys=(179.2, 219.2, 259.2, 299.2), w=14, h=24))

PCB_MM = {"full": (20, 25, 30), "name": (10, 15, 20)}
SMALLEST = (("full", "120 px", "30 mm", "20 mm"), ("name", "60 px", "16 mm", "10 mm"))
SPACING = (8, 16, 24, 36, 72)
SHEET = dict(w=1600, margin=72, title=72, text=28, label=24, small=22)

# Type roles: name, style, tracking, line height, weight, example.
TYPE = (("Title", "Bold", -20, 1.05, 700, "Tested before it is trusted"),
        ("Heading", "SemiBold", 0, 1.25, 600, "What we tested, and what we did not"),
        ("Text", "Regular", 0, 1.45, 400, "A read-only decoder and linter for DDR5 SPD data."),
        ("Label, menu, button", "Medium", 0, 1.3, 500, "Memory   Tools   Standard   Source"))


def contrast(a, b):
    """WCAG 2 contrast ratio of two #RRGGBB colours, 1 to 21."""
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ------------------------------------------------------------- the engine
def rect_d(x, y, w, h):
    return f"M{x:.4f} {y:.4f}L{x + w:.4f} {y:.4f}L{x + w:.4f} {y + h:.4f}L{x:.4f} {y + h:.4f}Z"


def hole_d(x, y, w, h):
    """The same rectangle, turned the other way: a hole with both fill rules."""
    return f"M{x:.4f} {y:.4f}L{x:.4f} {y + h:.4f}L{x + w:.4f} {y + h:.4f}L{x + w:.4f} {y:.4f}Z"


class Kit:
    """One engine session that writes into one folder and remembers what it wrote.

    Use one document per file: doc(), draw, export, close(). Colours are the names in PALETTE;
    in a CMYK document they become the inks in INK. `records` holds a manifest entry per file."""

    def __init__(self, vc, out):
        self.vc, self.out, self.records, self.cmyk, self.used = vc, out, {}, False, set()

    # ---- documents
    def doc(self, name, w, h, title, description, units="Pixels", cmyk=False):
        mode = dict(colorMode="cmyk") if cmyk else {}
        self.vc.cmd("file.new", width=round(w, 4), height=round(h, 4), units=units, name=name, **mode)
        self.vc.cmd("file.info", title=title, author=NAME, description=description)
        self.cmyk, self.used, self.w, self.h = cmyk, set(), w, h

    def close(self):
        self.vc.cmd("file.close")

    def colour(self, name):
        if name.startswith("#"):
            self.used.add(name.upper())
            return name
        self.used.add(art.PALETTE[name])
        return art.INK[name] if self.cmyk else art.PALETTE[name]

    # ---- drawing. Nothing here has an outline: lines are filled shapes.
    def path(self, d, colour):
        return self.vc.tool("draw_path", d=d, closed=True, fill=self.colour(colour), stroke="none")["id"]

    def rect(self, x, y, w, h, colour):
        return self.path(rect_d(x, y, w, h), colour)

    def frame(self, x, y, w, h, line, colour):
        """A rectangle's outline, `line` thick, inside x, y, w, h."""
        return self.path(rect_d(x, y, w, h) + hole_d(x + line, y + line, w - 2 * line, h - 2 * line), colour)

    def logo(self, which, x, y, w, colour):
        """`name` or `full`, w wide, with the top left corner of its ink at (x, y). Returns its height."""
        x0, _, x1, _ = art.BOX[which]
        d, _, h = art.art(which, w / (x1 - x0), x, y)
        self.path(d, colour)
        return h

    def icon(self, x, y, side, tile="black", letter="white"):
        self.rect(x, y, side, side, tile)
        k = side / art.ICON["side"]
        self.path(art.place(art.JOIN, art.ICON["scale"] * k, x + art.ICON["dx"] * k, y + art.ICON["dy"] * k), letter)

    def text(self, s, x, base, size, colour="black", style="Regular", tracking=0, right=False, tnum=False):
        """One line of Archivo as outlines, its first baseline at (x, base); x is its right end if
        `right`. Returns the width of the line, side bearings included."""
        vc = self.vc
        t = vc.tool("add_text", x=x, y=base, text=s, font=FONT, size=size, color=self.colour(colour),
                    justify="right" if right else "left")["id"]
        more = dict(featureChanges=["tnum"]) if tnum else {}
        vc.cmd("text.setStyle", id=t, style=style, tracking=tracking, **more)
        b = self.bounds(t)
        vc.cmd("select.set", ids=[t])
        vc.cmd("type.createOutlines")
        return b["width"]

    def bounds(self, oid):
        n = self.vc.cmd("document.node", id=oid, summary=True)
        return n.get("bounds") or n["summary"]["bounds"]

    def title(self, lines, x, base, size, colour="black", lead=1.05):
        """Bold lines, tracking -20; `base` is the baseline of the LAST line. Returns the widest."""
        n = len(lines)
        return max(self.text(s, x, base - (n - 1 - i) * size * lead, size, colour, "Bold", -20)
                   for i, s in enumerate(lines))

    def square(self, state, x, y, side):
        """The square of a test state: "passed", "not run" or "failed"."""
        if state == "passed":
            self.rect(x, y, side, side, "gold")
        elif state == "not run":
            self.frame(x, y, side, side, max(1.0, side * STATE["line"] / STATE["side"]), "black")
        elif state == "failed":
            self.rect(x, y, side, side, "black")
            a, b, t = side * STATE["cross"], side * (1 - STATE["cross"]), side * STATE["arm"] / 2 ** 0.5
            m, c = side / 2, []
            for px, py in ((a, a + t), (m - t, m), (a, b - t), (a + t, b), (m, m + t), (b - t, b),
                           (b, b - t), (m + t, m), (b, a + t), (b - t, a), (m, m - t), (a + t, a)):
                c.append(f"{x + px:.4f} {y + py:.4f}")
            self.path("M" + "L".join(c) + "Z", "white")
        else:
            raise ValueError(state)

    def state(self, state, words, x, base, size, colour="black"):
        """A square with its words. Returns the width of both."""
        side = STATE["side"] * size
        self.square(state, x, base - CAP * size / 2 - side / 2, side)
        dx = side + STATE["gap"] * size
        return dx + self.text(words, x + dx, base, size, colour, "SemiBold")

    # ---- files
    def record(self, rel, **facts):
        self.records[rel] = dict(facts, colours=sorted(self.used))

    def path_of(self, rel):
        p = os.path.join(self.out, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def export(self, rel, width=None, **facts):
        """Write the open document to `rel`. `width`: the exact width of a PNG in pixels."""
        opts = {}
        if rel.endswith(".eps"):
            opts = dict(previewFormat="none", thumbnails=False)
        if width:
            opts = dict(width=width)
            facts["px"] = [width, round(self.h * width / self.w)]
        fresh_export(self.vc, self.path_of(rel), **(dict(options=opts) if opts else {}))
        self.record(rel, **facts)

    def source(self, stem):
        """Save the open document, compressed, and wait until it is on disk."""
        p = self.path_of(f"source/{stem}.vectorcraft")
        if os.path.exists(p):
            os.remove(p)
        self.vc.cmd("document.save", path=p, compress=True)
        end, last = time.monotonic() + 10, -1
        while time.monotonic() < end:
            size = os.path.getsize(p) if os.path.exists(p) else -1
            if size > 0 and size == last:
                return self.record(f"source/{stem}.vectorcraft", kind="source")
            last = size
            time.sleep(0.1)
        raise TimeoutError(f"VectorCraft did not finish writing {p}")


# ------------------------------------------------------------- steps
def avatar(k):
    k.doc("avatar", 1024, 1024, NAME, "The avatar of the organisation: the joined C and T, white on black.")
    k.icon(0, 0, 1024)
    for px in AVATAR:
        k.export(f"web/avatar-{px}.png", width=px, kind="icon", clear=False)
    k.source("avatar")
    k.close()


def card(k, key, gold=ORG_CARD_GOLD, rel=None):
    """One social card. The organisation's has the tagline, the others a title and one line."""
    c, m, spec = CARD, CARD["margin"], CARDS[key]
    title = NAME if spec is None else f"{spec[0]}, {NAME}"
    k.doc(f"card-{key}", c["w"], c["h"], title, TAGLINE if spec is None else spec[1])
    k.rect(0, 0, c["w"], c["h"], "black")
    if spec is None:
        k.logo("full", m, m, c["full_w"], "white")
        x, base = m, c["h"] - m
        if gold:
            side = CAP * c["title"]
            k.rect(m, base - 2 * c["title"] * c["lead"] - side, side, side, "gold")
            x = m + side + 0.34 * c["title"]
        wide = k.title(TAGLINE_LINES, x, base, c["title"], "white", c["lead"])
    else:
        k.logo("name", m, m, c["name_w"], "white")
        base = c["h"] - m
        x = m
        wide = max(k.text(spec[1], m, base, c["line"], "white"),
                   k.title((spec[0],), m, base - c["line_gap"], c["title"], "white"))
    if x + wide > c["w"] - m:
        raise ValueError(f"card {key}: a line ends at {x + wide:.0f}, past {c['w'] - m}")
    k.export(rel or f"web/social-card-{key}.png", width=c["w"], kind="card", clear=False)
    k.source(f"social-card-{key}")
    k.close()


def cards(k):
    for key in CARDS:
        card(k, key)


def cover(k):
    """The design guide cover, A4, in CMYK."""
    c, s = COVER, A4[0] / COVER["w"]
    k.doc("design-guide-cover", *A4, f"DDR4 UDIMM design guide, {NAME}",
          "The cover of a design guide. The design is not built yet.", units="Millimeters", cmyk=True)
    left, right = c["margin"] * s, (c["w"] - c["margin"]) * s
    k.rect(0, 0, *A4, "white")
    k.logo("full", left, c["logo_y"] * s, c["logo_w"] * s, "black")
    for t, b in zip(c["right"], c["right_base"]):
        k.text(t, right, b * s, c["right_size"] * s, right=True)
    for t, b in zip(c["title"], c["title_base"]):
        k.text(t, left, b * s, c["title_size"] * s, style="Bold", tracking=-20)
    k.text(c["line"], left, c["line_base"] * s, c["line_size"] * s)
    for i, (label, value) in enumerate(c["rows"]):
        y = c["rule_top"] + i * c["rule_step"]
        k.rect(left, (y - c["rule"] / 2) * s, right - left, c["rule"] * s, "black")
        k.text(label, left, (y + c["row_base"]) * s, c["row_size"] * s)
        k.text(value, c["value_x"] * s, (y + c["row_base"]) * s, c["row_size"] * s)
    k.export("templates/design-guide-cover.pdf", kind="print", mm=[210, 297])
    k.source("design-guide-cover")
    k.close()


def board(k):
    """The brand board: the approved board on the left, the rest of the system on the right."""
    b = BOARD
    m, col, gap = b["margin"], b["col"], b["gap"]
    k.doc("brand-board", b["w"], b["h"], f"{NAME} brand board",
          "The logo in black and white, the icon, the colours, the typeface and the test states.")
    k.rect(0, 0, b["w"], b["h"], "white")
    z = 1.6                                        # the approved board, 1.6 times
    for y, ground, ink in ((m, "paper", "black"), (m + 600 + gap, "black", "white")):
        k.rect(m, y, col, 600, ground)
        k.logo("full", m + 96 * z, y + 134.2 * z, 509.4 * z, ink)
    y = m + 2 * (600 + gap)                        # the signal: a passed test and the main button
    k.frame(m, y, col, 262, 2, "rule")
    k.state("passed", "Test passed", m + 40 * z, y + 146, 27 * z)
    bw, bh = 237 * z, 63 * z
    bx, by = m + col - 40 * z - bw, y + 131 - bh / 2
    k.rect(bx, by, bw, bh, "gold")
    k.text("See the design", bx + 27.5 * z, y + 146, 27 * z, style="SemiBold")

    x = m + col + gap                              # right column
    half = (col - gap) / 2
    for i, (ground, ink) in enumerate((("paper", "black"), ("black", "white"))):
        k.rect(x + i * (half + gap), m, half, 280, ground)
        k.logo("name", x + i * (half + gap) + 90, m + 140 - 360 / 7.599 / 2, 360, ink)
    ix = x
    for side in (280, 140, 70, 35):
        k.icon(ix, m + 600 - side, side)
        ix += side + gap
    y = m + 600 + gap                              # colours
    sw = (col - 5 * 24) / 6
    for i, key in enumerate(("black", "white", "gold", "grey", "rule", "paper")):
        sx = x + i * (sw + 24)
        k.rect(sx, y, sw, sw, key)
        if key in ("white", "paper"):
            k.frame(sx, y, sw, sw, 2, "rule")
        k.text("Signal gold" if key == "gold" else key.capitalize(), sx, y + sw + 36, 24, style="SemiBold")
        k.text(art.PALETTE[key], sx, y + sw + 68, 24, "grey")
    k.title(("Open hardware, tested", "before it is trusted."), x, y + 480, 84)
    k.text("Archivo. Say what was tested, and what was not.", x, y + 560, 36, "grey")
    y = m + 2 * (600 + gap)                        # the three test states
    k.frame(x, y, col, 262, 2, "rule")
    sx = x + 64
    for state, words in (("passed", "Test passed"), ("not run", "Not run"), ("failed", "Test failed")):
        sx += k.state(state, words, sx, y + 143.5, 36) + 72
    k.export("guide/brand-board.svg", kind="guide")
    k.export("guide/brand-board.png", width=b["w"], kind="guide", clear=False)
    k.source("brand-board")
    k.close()


def logos(k):
    """full and name in black and white, and the icon: SVG, PNG, then PDF and EPS in print inks."""
    for which in ("full", "name"):
        x0, y0, x1, y1 = art.BOX[which]
        for colour in ("black", "white"):
            stem, title = f"pactolus-{which}-{colour}", NAME
            about = ("The logo" if which == "full" else "The name alone") + f", {colour}."
            k.doc(stem, SCREEN_W, SCREEN_W * (y1 - y0) / (x1 - x0), title, about)
            k.logo(which, 0, 0, SCREEN_W, colour)
            k.export(f"svg/{stem}.svg", kind="logo", logo=which)
            for px in PNG_LOGO:
                k.export(f"png/{stem}-{px}.png", width=px, kind="logo", logo=which, clear=True)
            k.source(stem)
            k.close()
            mm = PRINT_MM[which]
            d, w, h = art.art_mm(which, mm)
            k.doc(stem + "-print", w, h, title, about, units="Millimeters", cmyk=True)
            k.path(d, colour)
            for ext in ("pdf", "eps"):
                k.export(f"{ext}/{stem}.{ext}", kind="logo", logo=which, ink=colour, mm=mm)
            k.source(stem + "-print")
            k.close()
    stem, about = "pactolus-icon", "The icon: the joined C and T, white on black."
    k.doc(stem, 1024, 1024, NAME, about)
    k.icon(0, 0, 1024)
    k.export(f"svg/{stem}.svg", kind="logo", logo="icon")
    for px in PNG_ICON:
        k.export(f"png/{stem}-{px}.png", width=px, kind="logo", logo="icon", clear=False)
    k.source(stem)
    k.close()
    side = PRINT_MM["icon"] * art.MM
    k.doc(stem + "-print", side, side, NAME, about, units="Millimeters", cmyk=True)
    k.icon(0, 0, side)
    for ext in ("pdf", "eps"):
        k.export(f"{ext}/{stem}.{ext}", kind="logo", logo="icon", ink="icon", mm=PRINT_MM["icon"])
    k.source(stem + "-print")
    k.close()


def web(k):
    """Favicons, app icons and the profile header."""
    k.doc("favicon", 512, 512, NAME, "The icon for browser tabs and apps.")
    k.icon(0, 0, 512)
    k.export("web/favicon.svg", kind="logo", logo="icon")
    for px in FAVICON_PNG:
        k.export(f"web/favicon-{px}.png", width=px, kind="logo", logo="icon", clear=False)
    for px in APP_ICON:
        k.export(f"web/app-icon-{px}.png", width=px, kind="logo", logo="icon", clear=False)
    k.source("favicon")
    k.close()
    k.doc("favicon-16", 16, 16, NAME, "The icon for 16 px, drawn on whole pixels.")
    k.rect(0, 0, 16, 16, "black")
    k.path(art.ICON16, "white")
    k.export("web/favicon-16.png", width=16, kind="logo", logo="icon16", clear=False)
    k.source("favicon-16")
    k.close()
    c = HEADER
    k.doc("profile-header", c["w"], c["h"], NAME, TAGLINE)
    k.rect(0, 0, c["w"], c["h"], "black")
    k.logo("full", c["margin"], c["margin"], c["logo_w"], "white")
    k.title((TAGLINE,), c["margin"], c["h"] - c["margin"], c["size"], "white")
    k.export("web/profile-header.svg", kind="card")
    k.export("web/profile-header.png", width=c["w"], kind="card", clear=False)
    k.export("web/profile-header@2x.png", width=2 * c["w"], kind="card", clear=False)
    k.source("profile-header")
    k.close()


def pcb(k):
    """The logo in one colour at real sizes, and a page with the thinnest stroke of each."""
    rows = []
    for which, sizes in PCB_MM.items():
        for mm in sizes:
            d, w, h = art.art_mm(which, mm)
            stem = f"pactolus-{which}-{mm}mm"
            k.doc(stem, w, h, NAME, f"{mm} mm wide, for a circuit board.", units="Millimeters")
            k.path(d, "black")
            for ext in ("svg", "dxf"):
                k.export(f"pcb/{stem}.{ext}", kind="logo", logo=which, mm=mm)
            k.source(stem)
            k.close()
            x0, y0, x1, y1 = art.BOX[which]
            thin = art.THINNEST["line" if which == "full" else "name"] * mm / (x1 - x0)
            rows.append(f"| `{stem}` | {mm} mm | {mm * (y1 - y0) / (x1 - x0):.2f} mm | {thin:.3f} mm |")
    write(k, "pcb/README.md", """# The logo on a circuit board

One colour, at real size, as SVG and DXF. Both are in millimetres. Don't scale them: take the next size.

| File | Width | Height | Thinnest stroke |
|---|---|---|---|
""" + "\n".join(rows) + """

- **Smallest sizes:** `full` at 20 mm and `name` at 10 mm.
- **Compare the thinnest stroke with your board house's smallest silkscreen line before you order.** The limits differ between houses. When the stroke is thinner than the limit, take the next size, or `name`.
- **No gold ink.** On a real module, the gold is the gold of the contacts.
- **Not tested:** the sizes are calculated. No board carries the logo yet, and no circuit-board program has read these files.
""")


def site(k):
    """The website header, 1600 wide. Its one button is the main action, so it is gold."""
    c = SITE
    s = c["out_w"] / c["w"]
    k.doc("website-header", c["out_w"], c["h"] * s, f"Website header, {NAME}", TAGLINE)
    left, right = c["margin"] * s, (c["w"] - c["margin"]) * s
    k.rect(0, 0, c["out_w"], c["h"] * s, "white")
    k.logo("name", left, c["logo_y"] * s, c["logo_w"] * s, "black")
    x = right
    for word in reversed(c["menu"]):
        x -= k.text(word, x, c["menu_base"] * s, c["menu_size"] * s, style="Medium", right=True) + c["menu_gap"] * s
    k.title(TAGLINE_LINES, left, c["title_base"] * s, c["title_size"] * s)
    bx, by, bw, bh = c["button_box"]
    k.rect(bx * s, by * s, bw * s, bh * s, "gold")
    k.text(c["button"], (bx + c["button_text"][0]) * s, c["button_text"][1] * s, c["button_size"] * s, style="SemiBold")
    k.export("templates/website-header.svg", kind="template")
    k.source("website-header")
    k.close()


def module(k):
    """The logo on a memory module, redrawn from the approved drawing."""
    c, z = MODULE, MODULE["z"]
    w = c["w"]

    def box(x, y, bw, bh, colour):
        if x < w:
            k.rect(x * z, y * z, (min(x + bw, w) - x) * z, bh * z, colour)

    k.doc("module-drawing", w * z, c["h"] * z, f"Drawing of a memory module with the {NAME} logo",
          "A drawing. The module has not been built.")
    k.rect(0, 0, w * z, c["h"] * z, c["ground"])
    out, arc = [], 0
    for t in c["outline"].replace("M", " M ").replace("L", " L ").replace("A", " A ").replace("Z", " Z").split():
        if t in "MLAZ":
            arc = 0 if t == "A" else None
            out.append(t)
        else:                                      # an arc's rotation and flags (2, 3, 4) are not lengths
            out.append(t if arc in (2, 3, 4) else f"{float(t) * z:.4f}")
            arc = arc + 1 if arc is not None else None
    k.path(" ".join(out), c["board"])
    g = c["contacts"]
    x = g["x"]
    while x < w:
        box(x, g["y"], g["w"], g["h"], c["contact"])
        x += g["step"]
    x0, y0, cw, ch, step = c["chips"]
    for i in range(4):
        x, r = x0 + i * step, lambda v: min(v, w)  # the last chip runs off the picture
        a, b, e, f = x - 1.2, y0 - 1.2, r(x + cw + 1.2), y0 + ch + 1.2
        a2, b2, e2, f2 = x + 1.2, y0 + 1.2, r(x + cw - 1.2), y0 + ch - 1.2
        k.path(rect_d(a * z, b * z, (e - a) * z, (f - b) * z) + hole_d(a2 * z, b2 * z, (e2 - a2) * z, (f2 - b2) * z), c["silk"])
        box(x + 7, y0 + 7, cw - 14, ch - 14, c["chip"])
        cx, cy = (x + 21) * z, (y0 + 21) * z
        k.path("".join(f"M{cx - q:.4f} {cy:.4f}A{q:.4f} {q:.4f} 0 1 {t} {cx + q:.4f} {cy:.4f}"
                       f"A{q:.4f} {q:.4f} 0 1 {t} {cx - q:.4f} {cy:.4f}Z" for q, t in ((6 * z, 1), (4 * z, 0))), c["mark"])
        for y in c["caps"]["ys"]:
            box(x + c["caps"]["dx"], y, c["caps"]["w"], c["caps"]["h"], c["pad"])
            box(x + c["caps"]["dx"], y + 6, c["caps"]["w"], 12, c["body"])
    lx, ly, lw = c["logo"]
    k.logo("full", lx * z, ly * z, lw * z, "white")
    k.export("templates/module-drawing.svg", kind="template")
    k.source("module-drawing")
    k.close()


# ------------------------------------------------------------- the guide sheets
def sheet(k, stem, h, title, sentence):
    c = SHEET
    k.doc(stem, c["w"], h, f"{title}, {NAME}", sentence)
    k.rect(0, 0, c["w"], h, "white")
    k.title((title,), c["margin"], 136, c["title"])
    k.text(sentence, c["margin"], 196, c["text"], "grey")


def sheet_done(k, stem):
    k.export(f"guide/{stem}.svg", kind="guide")
    k.export(f"guide/{stem}.png", width=SHEET["w"], kind="guide", clear=False)
    k.source(stem)
    k.close()


def span(k, a, b, at, words, upright=False, side=1):
    """A measure: a thin line from a to b with end ticks, and its words beside it."""
    t = 2
    if upright:
        k.rect(at - t / 2, a, t, b - a, "black")
        for y in (a, b - t):
            k.rect(at - 9, y, 18, t, "black")
        k.text(words, at + side * 20, (a + b) / 2 + 8, SHEET["label"], right=side < 0)
    else:
        k.rect(a, at - t / 2, b - a, t, "black")
        for x in (a, b - t):
            k.rect(x, at - 9, t, 18, "black")
        k.text(words, a, at + 38, SHEET["label"])


def guide_join(k):
    sheet(k, "construction", 1240, "The join", "We read it as claim and test: one stroke, because we don't publish one without the other.")
    m, w = SHEET["margin"], SHEET["w"] - 2 * SHEET["margin"]
    s = w / art.WIDTH
    k.logo("name", m, 270, w, "black")
    span(k, m + 1346 * s, m + 2606 * s, 500, "The join: the C runs into the bar of the T")
    q = 900 / 1260                                 # the join alone, 900 wide
    x, y = m + 150, 620
    at = lambda u: x + (u - 1346) * q              # noqa: E731
    up = lambda v: y + (v + 700) * q               # noqa: E731
    k.rect(m, 590 - 14, w, 2, "rule")
    k.path(art.place(art.JOIN, q, at(0), up(0)), "black")
    span(k, up(-700), up(0), m + 90, "700", upright=True, side=-1)
    span(k, up(-700), up(-578), at(2606) + 30, "122, the bar", upright=True)
    k.rect(at(2178), up(0) + 24, 176 * q, 2, "black")
    for u in (2178, 2354):
        k.rect(at(u) - 1, up(0) + 15, 2, 18, "black")
    k.text("176, the stem", at(2354) + 20, up(0) + 32, SHEET["label"])
    sheet_done(k, "construction")


def guide_clear(k):
    sheet(k, "clear-space", 900, "Clear space", "Keep half the height of the capitals free on every side. Nothing else goes in there.")
    m = SHEET["margin"]
    for which, x, w in (("full", m, 620), ("name", m + 800, 520)):
        x0, y0, x1, y1 = art.BOX[which]
        s = w / (x1 - x0)
        c, h = art.CLEAR * s, (y1 - y0) * s
        y = 300
        k.rect(x, y, w + 2 * c, h + 2 * c, "paper")
        k.frame(x, y, w + 2 * c, h + 2 * c, 2, "black")
        k.logo(which, x + c, y + c, w, "black")
        span(k, x, x + c, y + h + 2 * c + 40, "X")
        k.text(f"{which}: X is {100 * art.CLEAR / (x1 - x0):.2f} % of the logo's width", x, y + h + 2 * c + 130, SHEET["label"])
    k.text("X = half the height of the capitals of PACTOLUS: 350 of the 5,426 units that the name is wide.", m, 800, SHEET["label"])
    sheet_done(k, "clear-space")


def guide_small(k):
    sheet(k, "smallest-sizes", 860, "Smallest sizes", "The logos below have their smallest screen size when this picture is shown 1600 px wide.")
    m = SHEET["margin"]
    cols = (m, m + 420, m + 760, m + 1100)
    k.logo("full", cols[0], 290, 120, "black")
    k.logo("name", cols[1], 290, 60, "black")
    k.icon(cols[2], 290, 32)
    k.rect(cols[3], 290, 16, 16, "black")
    k.path(art.place(art.ICON16, 1, cols[3], 290), "white")
    for x, t in zip(cols, ("full, 120 px", "name, 60 px", "icon, 32 px", "icon at 16 px, its own drawing")):
        k.text(t, x, 370, SHEET["label"])
    y = 470
    for i, row in enumerate((("", "Screen", "Print", "Circuit board"),) + SMALLEST + (("icon", "16 px", "", ""),)):
        k.rect(m, y + i * 62, SHEET["w"] - 2 * m, 2, "black")
        for x, t in zip(cols, row):
            if t:
                k.text(t, x, y + i * 62 + 41, SHEET["label"], style="SemiBold" if i == 0 else "Regular", tnum=i > 0)
    k.text("Below these sizes, use the next smaller logo: name instead of full, the icon instead of name.", m, 790, SHEET["label"], "grey")
    sheet_done(k, "smallest-sizes")


def guide_colour(k):
    sheet(k, "colours", 1240, "Colours", "Black and white carry the brand. Gold is a signal, and nothing else.")
    m, p, c = SHEET["margin"], art.PALETTE, SHEET["label"]
    names = dict(black="Black", white="White", gold="Signal gold", grey="Grey", rule="Rule", paper="Paper")
    use = dict(black="Logo, text, black grounds", white="Paper, logo on black", gold="A passed test, the one main button",
               grey="Second-level text on white", rule="Hairlines and frames on white", paper="Quiet panels on white")
    cols = (m + 100, m + 330, m + 500, m + 710, m + 960)
    for x, t in zip(cols, ("Name", "Hex", "RGB", "Ink, CMYK", "Use")):
        k.text(t, x, 272, c, style="SemiBold")
    for i, key in enumerate(names):
        y = 290 + i * 88
        k.rect(m, y, SHEET["w"] - 2 * m, 2, "black")
        k.rect(m, y + 14, 62, 62, key)
        if key in ("white", "paper"):
            k.frame(m, y + 14, 62, 62, 2, "rule")
        ink = art.INK.get(key)
        row = (names[key], p[key], " ".join(str(int(p[key][j:j + 2], 16)) for j in (1, 3, 5)),
               " / ".join(str(round(100 * ink[q])) for q in "cmyk") if ink else "Screen only", use[key])
        for x, t in zip(cols, row):
            k.text(t, x, y + 54, c, tnum=True)
    y = 870
    k.text("Contrast", m, y, 36, style="SemiBold")
    for i, (a, b, note) in enumerate((("black", "white", "Text"), ("grey", "white", "Text"), ("black", "gold", "Text on the main button"),
                                      ("gold", "black", "Signal on black"), ("gold", "white", "Never text. The square always has words beside it"))):
        yy = y + 24 + i * 62
        k.rect(m, yy, SHEET["w"] - 2 * m, 2, "black")
        k.text(f"{names[a]} on {names[b].lower()}", m, yy + 41, c)
        k.text(f"{contrast(p[a], p[b]):.2f} : 1", cols[2], yy + 41, c, tnum=True)
        k.text(note, cols[3], yy + 41, c)
    sheet_done(k, "colours")


def guide_type(k):
    sheet(k, "type", 1180, "Type: Archivo", "One typeface, four roles. Always choose the weight by name.")
    m, y = SHEET["margin"], 250
    for (role, style, track, lead, _, example), size in zip(TYPE, (88, 48, 32, 32)):
        k.rect(m, y, SHEET["w"] - 2 * m, 2, "black")
        k.text(role, m, y + 44, SHEET["label"], style="SemiBold")
        k.text(f"{style}, tracking {track}, line height {lead}".replace("-", "\u2212"), m + 330, y + 44, SHEET["label"], "grey")
        k.text(example, m, y + 76 + size * 0.9, size, style=style, tracking=track)
        y += 118 + size * 1.15
    k.rect(m, y, SHEET["w"] - 2 * m, 2, "black")
    k.text("Figures of equal width in tables", m, y + 44, SHEET["label"], style="SemiBold")
    for i, t in enumerate(("1,118.25 \u00b1 0.11 \u00b5s", "9,740.00 \u00b1 2.50 \u00b5s")):
        k.text(t, m + 860, y + 96 + i * 46, 36, right=True, tnum=True)
    k.text("\u00b1  \u00d7  \u2264  \u00b0  \u03a9  \u00b5", m + 960, y + 96, 36)
    sheet_done(k, "type")


def guide_gold(k):
    sheet(k, "gold-rule", 1260, "The gold rule", "Gold says one of two things: this passed its test, or this is the main action.")
    m, c = SHEET["margin"], SHEET["label"]
    bw, bh, gap = 464, 200, 32
    k.text("Right", m, 290, 36, style="SemiBold")
    k.text("Wrong", m, 660, 36, style="SemiBold")

    def cell(i, j, note):
        x, y = m + i * (bw + gap), (316, 686, 956)[j]
        k.frame(x, y, bw, bh, 2, "rule")
        k.text(note, x, y + bh + 36, SHEET["small"])
        return x, y

    def button(x, y, words, colour, ink):
        w = 254
        k.rect(x, y, w, 68, colour)
        k.text(words, x + 32, y + 43, 28, ink, "SemiBold")

    x, y = cell(0, 0, "A small square before a passed test")
    k.state("passed", "Test passed", x + 40, y + 110, 32)
    x, y = cell(1, 0, "One main button on a page, with black text")
    button(x + 40, y + 66, "See the design", "gold", "black")
    x, y = cell(2, 0, "Every other button is black")
    button(x + 40, y + 66, "Read the guide", "black", "white")
    x, y = cell(0, 1, "Gold text on white: 1.83 : 1, too weak to read")
    k.text("Tested on one board", x + 40, y + 112, 36, "gold", "SemiBold")
    x, y = cell(1, 1, "Gold for something that was not tested")
    k.state("passed", "Not yet built", x + 40, y + 110, 32)
    x, y = cell(2, 1, "Gold without words")
    k.rect(x + 40, y + 86, 28, 28, "gold")
    x, y = cell(0, 2, "A gold line or border")
    k.rect(x + 40, y + 120, 300, 6, "gold")
    k.text("DDR4 UDIMM", x + 40, y + 100, 36, style="SemiBold")
    x, y = cell(1, 2, "A gold ground")
    k.rect(x + 2, y + 2, bw - 4, bh - 4, "gold")
    k.text("DDR4 UDIMM", x + 40, y + 112, 36, style="SemiBold")
    x, y = cell(2, 2, "Two gold buttons: then neither is the main one")
    button(x + 40, y + 24, "See the design", "gold", "black")
    button(x + 40, y + 108, "Read the guide", "gold", "black")
    sheet_done(k, "gold-rule")


def guide(k):
    for f in (board, guide_join, guide_clear, guide_small, guide_colour, guide_type, guide_gold):
        f(k)


# ------------------------------------------------------------- text files
def write(k, rel, text, colours=()):
    with open(k.path_of(rel), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    k.used = {art.PALETTE[c] for c in colours}
    k.record(rel, kind="text")


def tokens(k):
    """Colours, type, spacing and clear space for web pages and programs, and the chart style."""
    p = art.PALETTE
    share = round(100 * art.CLEAR / art.WIDTH, 2)
    css = ["/* Pactolus Microelectronics: design tokens. Made by brand/tools/build_brand.py. */", ":root {"]
    css += [f"  --pactolus-{'signal-gold' if n == 'gold' else n}: {v};" for n, v in p.items()]
    css += ['  --pactolus-font: "Archivo", Arial, sans-serif;']
    roles = {}
    for role, style, track, lead, weight, _ in TYPE:
        key = role.split(",")[0].lower()
        roles[key] = dict(weight=weight, trackingEm=track / 1000, lineHeight=lead)
        css += [f"  --pactolus-{key}-weight: {weight};", f"  --pactolus-{key}-tracking: {track / 1000:g}em;",
                f"  --pactolus-{key}-line-height: {lead:g};"]
    css += [f"  --pactolus-space-{i + 1}: {v}px;" for i, v in enumerate(SPACING)]
    css += [f"  --pactolus-clear-space: {share}%; /* of the logo's width, on every side */", "}", ""]
    write(k, "tokens/pactolus.css", "\n".join(css), p)
    ink = {n: [round(100 * v[q]) for q in "cmyk"] for n, v in art.INK.items()}
    data = dict(name=NAME, colour=dict(p), inkCmykPercent=ink, font="Archivo", type=roles, spacingPx=list(SPACING),
                clearSpace=dict(shareOfLogoWidth=round(art.CLEAR / art.WIDTH, 4), rule="half the height of the capitals of PACTOLUS"))
    write(k, "tokens/tokens.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n", p)
    g = {n: v[1:] for n, v in p.items()}
    write(k, "figures/pactolus.mplstyle", f"""# Pactolus Microelectronics chart style. Made by brand/tools/build_brand.py.
# First line: measured, solid black. Second line: simulated, dashed grey.
# Limit: ax.axhline(y, color="black", linewidth=0.8), with its name written on it.
# Gold is not in this file: use it only for the marker of a passed test, with words beside it.
font.family: sans-serif
font.sans-serif: Archivo, Arial, DejaVu Sans
font.size: 10
text.color: {g['black']}
figure.facecolor: {g['white']}
figure.dpi: 100
savefig.facecolor: {g['white']}
savefig.dpi: 200
svg.hashsalt: pactolus
axes.facecolor: {g['white']}
axes.edgecolor: {g['black']}
axes.linewidth: 0.8
axes.spines.top: False
axes.spines.right: False
axes.labelcolor: {g['black']}
axes.titlelocation: left
axes.titlesize: 13
axes.titlepad: 12
axes.axisbelow: True
axes.prop_cycle: cycler('color', ['{g['black']}', '{g['grey']}']) + cycler('linestyle', ['-', '--'])
lines.linewidth: 1.8
lines.dashed_pattern: 4, 2.5
xtick.color: {g['black']}
ytick.color: {g['black']}
xtick.direction: out
ytick.direction: out
legend.frameon: False
""", ("black", "white", "grey"))


# ------------------------------------------------------------- the manifest
HAND = {                                           # files that people write, and the brand colours they may name
    ".gitattributes": (), "LICENSE-BRAND.md": (), "README.md": tuple(art.PALETTE),
    "figures/build_demo.py": ("black", "white", "gold", "grey"), "figures/demo.png": ("black", "white", "gold", "grey"),
    "tools/LICENSE-APACHE.txt": (), "tools/LICENSE-vcdriver.txt": (), "tools/build_brand.py": (),
    "tools/check_brand.py": tuple(art.PALETTE), "tools/install_fonts.py": (), "tools/pactolus_art.py": tuple(art.PALETTE),
    "tools/vcdriver.py": (),
}


def manifest(out, records):
    """Write manifest.json: what each file is, its size in bytes, its fingerprint and the colours it may use."""
    files = dict(records)
    for rel, colours in HAND.items():
        if os.path.exists(os.path.join(out, *rel.split("/"))):
            files[rel] = dict(kind="demo" if rel.endswith(".png") else "text", colours=sorted(art.PALETTE[c] for c in colours))
    for rel in sorted(files):
        with open(os.path.join(out, *rel.split("/")), "rb") as f:
            raw = f.read()
        facts = {a: b for a, b in files[rel].items() if a not in ("bytes", "sha256")}
        files[rel] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), **facts)
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write('{\n"name": "' + NAME + '",\n"files": {\n')
        f.write(",\n".join(f"{json.dumps(rel)}: {json.dumps(files[rel])}" for rel in sorted(files)))
        f.write("\n}\n}\n")
    return len(files)


STEPS = {"logos": logos, "avatar": avatar, "web": web, "cards": cards, "pcb": pcb, "cover": cover, "site": site,
         "module": module, "guide": guide, "tokens": tokens}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or "--help" in sys.argv:
        sys.exit(__doc__)
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    art.check()
    if "--manifest" in sys.argv:
        with open(os.path.join(out, "manifest.json"), encoding="utf-8") as f:
            print(manifest(out, json.load(f)["files"]), "files in the manifest")
        return
    steps = args[1:] if "--only" in sys.argv else list(STEPS)
    start = time.monotonic()
    with VC(out) as vc:
        k = Kit(vc, out)
        print("VectorCraft", vc.version().get("version"))
        for name in steps:
            STEPS[name](k)
            print(f"  {name}: {len(k.records)} files so far, {time.monotonic() - start:.0f} s")
    if steps == list(STEPS):
        print(manifest(out, k.records), "files in the manifest")


if __name__ == "__main__":
    main()
