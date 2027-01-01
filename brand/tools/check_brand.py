# SPDX-License-Identifier: Apache-2.0
"""Check the Pactolus Microelectronics brand kit. Standard library only, and no VectorCraft.

Usage, from the repository root:
    python -I brand/tools/check_brand.py                  check the kit this script belongs to
    python -I brand/tools/check_brand.py <folder>         check a kit in another folder
    python -I brand/tools/check_brand.py --self-test      plant faults in a copy, and see each one found

It reads the finished files, and it has its own list of what must exist (expected()), so a mistake in
the build can't excuse itself through the manifest. What it checks:
  1. The folder, the manifest and the list below name the same files, and every size and fingerprint fits.
  2. Every SVG shows its whole page and has the right title. It holds filled shapes only: no live text,
     picture, link, gradient, filter, opacity or any other attribute, and only its allowed colours.
  3. Every logo in SVG, PDF, EPS and DXF is the locked artwork: each contour in its place, turning the
     right way (so every hole is open and nothing is mirrored), and the ink within 0.05 %. The same goes
     for the logos inside the templates, the header and the guide.
  4. PDF and EPS logos use pure black or white ink. Files with a real size have it, within 0.01 mm.
  5. Every PNG has its exact size and title, and shows its drawing, compared point by point along some of
     its rows. Logos have a clear background, and everything else has none.
  6. Gold is only in the files listed in GOLD_OK, and in no logo.
  7. The colours of the palette reach 4.5 : 1 for text and 3 : 1 for graphics, with two exemptions that
     are printed. The tokens, the chart style and the guide name the same colours as the palette.
  8. The name is spelled right in every title and alt text, links in the documents lead to a file, and the
     black logo is for light pages. The licence is the one the owner chose, word for word.
  9. No file holds a path of somebody's computer, also not inside its compressed parts. No text file and
     no SVG holds an e-mail address or a credit to a writing tool.
Exits 1 when anything fails, after printing all of it.

What it can't see: the words in a picture, a template or a guide sheet, also when they are missing (it
compares titles instead); the look of the cards apart from their logo; what the example chart shows; the
type and spacing values in the tokens; whether a sentence in the guide is true; how another program shows
the files; and anything about a printed or manufactured result. The fingerprints in the manifest show
when such a file was changed after the build, but not when it was built wrong.
"""
import base64
import bisect
import gzip
import hashlib
import json
import multiprocessing
import os
import re
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pactolus_art as art  # noqa: E402
from build_brand import contrast  # noqa: E402

NAME = "Pactolus Microelectronics"
GOLD = "#F2B600"
MM = 72 / 25.4
# Fingerprints of the approved outlines. They change only when the owner approves new artwork.
LOCKED = {"NAME + LINE": "4c37a3beaa035fd88cb7b8b20c73f158351fb72d9113c78646c1816d8732b6b1", "icon": "2a43f3d1b33919e9dba3e2282175c87a6015f65b059331edfe5f18c7a66514e3", "icon at 16 px": "c43d1d020d357931009a9cd996d60ca74a1deb9e946bff5dee89516e6ddca5ac"}
LICENCE = "32fb6544395c1208f35ac855a4b219883e1e683d189c2265e331c567eca9a7a4"     # the legal code of CC BY-ND 4.0
CARDS = {"organisation": NAME, "ddr4-udimm": f"DDR4 UDIMM, {NAME}", "spdr": f"spdr, {NAME}",
         "open-fast-profile": f"Open Fast Profile, {NAME}", "keyway": f"Keyway, {NAME}", "ofp-studio": f"OFP Studio, {NAME}"}
SHEETS = {  # size, title, and the logos on it
    "brand-board": ((2400, 1662), f"{NAME} brand board", ("full black", "full white", "name black", "name white")),
    "construction": ((1600, 1240), f"The join, {NAME}", ("name black",)),
    "clear-space": ((1600, 900), f"Clear space, {NAME}", ("full black", "name black")),
    "smallest-sizes": ((1600, 860), f"Smallest sizes, {NAME}", ("full black", "name black")),
    "colours": ((1600, 1240), f"Colours, {NAME}", ()),
    "type": ((1600, 1180), f"Type: Archivo, {NAME}", ()),
    "gold-rule": ((1600, 1260), f"The gold rule, {NAME}", ())}
GOLD_OK = {"templates/website-header.svg", "tokens/pactolus.css", "tokens/tokens.json", "README.md",
           "figures/build_demo.py", "figures/demo.png", "tools/pactolus_art.py", "tools/check_brand.py"} | {
    f"guide/{s}.{x}" for s in ("brand-board", "colours", "gold-rule") for x in ("svg", "png")}
MODULE = {"#E9E9E9", "#141516", "#E2B24C", "#F2F2F2", "#2A2C2E", "#8A8D90", "#C9A35A", "#8B8271", "#FFFFFF"}


# ------------------------------------------------------------- what must exist
def expected():
    """{path: facts}. Facts: title, logo (which artwork), colour, mm (real width), px (size of a PNG),
    page (size of another page), clear (background), logos (those on a larger page), at (x, y and width
    of the logo on a card), drawing (the SVG of the same picture)."""
    e, src = {}, {}
    for which, ratio in (("full", 1149.9 / 5426), ("name", 714 / 5426)):
        for colour in ("black", "white"):
            s, f = f"pactolus-{which}-{colour}", dict(logo=which, colour=colour, title=NAME)
            e[f"svg/{s}.svg"] = f
            for x in ("pdf", "eps"):
                e[f"{x}/{s}.{x}"] = dict(f, mm=100)
            for w in (512, 1024, 2048, 4096):
                e[f"png/{s}-{w}.png"] = dict(f, px=(w, round(w * ratio)), clear=True)
            src[s] = src[s + "-print"] = NAME
        for mm in ((20, 25, 30) if which == "full" else (10, 15, 20)):
            s = f"pactolus-{which}-{mm}mm"
            for x in ("svg", "dxf"):
                e[f"pcb/{s}.{x}"] = dict(logo=which, colour="black", mm=mm, title=NAME)
            src[s] = NAME
    icon = dict(logo="icon", colour="white", title=NAME)
    e["svg/pactolus-icon.svg"] = e["web/favicon.svg"] = icon
    e["pdf/pactolus-icon.pdf"] = e["eps/pactolus-icon.eps"] = dict(icon, mm=30)
    for stem, sizes in (("png/pactolus-icon", (64, 128, 256, 512, 1024)), ("web/favicon", (32, 48)),
                        ("web/app-icon", (180, 192, 512)), ("web/avatar", (500, 1024))):
        for w in sizes:
            e[f"{stem}-{w}.png"] = dict(icon, px=(w, w), clear=False)
    e["web/favicon-16.png"] = dict(logo="icon16", colour="white", px=(16, 16), clear=False, title=NAME)
    header = dict(title=NAME, drawing="web/profile-header.svg")
    e["web/profile-header.svg"] = dict(title=NAME, page=(1280, 320), logos=("full white",))
    e["web/profile-header.png"] = dict(header, px=(1280, 320), clear=False)
    e["web/profile-header@2x.png"] = dict(header, px=(2560, 640), clear=False)
    for c, title in CARDS.items():
        at = (72, 72, 400, "full") if c == "organisation" else (72, 72, 360, "name")
        e[f"web/social-card-{c}.png"] = dict(px=(1280, 640), clear=False, limit=10 ** 6, title=title, at=at)
        src[f"social-card-{c}"] = title
    for s, (px, title, logos) in SHEETS.items():
        e[f"guide/{s}.svg"] = dict(title=title, page=px, logos=logos)
        e[f"guide/{s}.png"] = dict(title=title, px=px, clear=False, drawing=f"guide/{s}.svg")
        src[s] = title
    cover, site, module = (f"DDR4 UDIMM design guide, {NAME}", f"Website header, {NAME}",
                           f"Drawing of a memory module with the {NAME} logo")
    e["templates/design-guide-cover.pdf"] = dict(title=cover, page=(210, 297), logos=("full black",))
    e["templates/website-header.svg"] = dict(title=site, page=(1600, 653.061), logos=("name black",))
    e["templates/module-drawing.svg"] = dict(title=module, page=(1680, 1000), logos=("full white",))
    e["figures/demo.png"] = dict(px=(1600, 900), clear=False, title=f"{NAME} example chart, invented data")
    for s in ("pactolus-icon", "pactolus-icon-print", "favicon", "favicon-16", "avatar", "profile-header"):
        src[s] = NAME
    src.update({"design-guide-cover": cover, "website-header": site, "module-drawing": module})
    for s, title in src.items():
        e[f"source/{s}.vectorcraft"] = dict(title=title)
    for s in ("figures/build_demo.py", "figures/pactolus.mplstyle", "pcb/README.md", "tokens/pactolus.css", "tokens/tokens.json",
              "README.md", "LICENSE-BRAND.md", ".gitattributes", "tools/LICENSE-APACHE.txt", "tools/LICENSE-vcdriver.txt",
              "tools/build_brand.py", "tools/check_brand.py", "tools/install_fonts.py", "tools/pactolus_art.py", "tools/vcdriver.py"):
        e[s] = {}
    return e


# ------------------------------------------------------------- geometry
def contours(d, n=64):
    """Absolute M L C Z path data as closed lists of points, each curve cut into n straight pieces."""
    t = re.findall(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:[eE]-?\d+)?", d)
    out, i, cmd = [], 0, None
    while i < len(t):
        if t[i].isalpha():
            cmd, i = t[i], i + 1
        if cmd == "Z":
            continue
        k = {"M": 2, "L": 2, "C": 6}[cmd]          # anything else is a KeyError, and so a failure
        v = [float(x) for x in t[i:i + k]]
        i += k
        if cmd == "M":
            out.append([(v[0], v[1])])
            cmd = "L"
        elif cmd == "L":
            out[-1].append((v[0], v[1]))
        else:
            (x0, y0), (x1, y1, x2, y2, x3, y3) = out[-1][-1], v
            for s in range(1, n + 1):
                u = s / n
                w = 1 - u
                a, b, c, e = w ** 3, 3 * w * w * u, 3 * w * u * u, u ** 3
                out[-1].append((a * x0 + b * x1 + c * x2 + e * x3, a * y0 + b * y1 + c * y2 + e * y3))
    return out


def area(c):
    """Signed area of one closed contour (the shoelace formula)."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])) / 2


def box(c):
    xs, ys = [p[0] for p in c], [p[1] for p in c]
    return min(xs), min(ys), max(xs), max(ys)


def artwork(which, w):
    """The locked artwork as path data, for a page w wide."""
    if which == "icon":
        return art.icon(w)
    if which == "icon16":
        return art.place(art.ICON16, w / 16)
    return art.art(which, w / art.WIDTH)[0]


def same_shape(d, which, w):
    """Why the path data `d` on a page w wide is not the locked artwork, or nothing."""
    got, want = contours(d), contours(artwork(which, w))
    if len(got) != len(want):
        return [f"{len(got)} contours, and the artwork has {len(want)}"]
    out, left = [], list(got)
    for c in want:
        b = box(c)
        near = min(left, key=lambda g: max(abs(p - q) for p, q in zip(box(g), b)))
        left.remove(near)
        off = max(abs(p - q) for p, q in zip(box(near), b)) / w
        if off > 1e-4:
            out.append(f"a contour is {100 * off:.3f} % of the width out of place")
        elif area(near) * area(c) <= 0:
            out.append("a contour turns the wrong way: a hole is filled, or the logo is mirrored")
        elif abs(area(near) / area(c) - 1) > 3e-3:
            out.append("a contour has another shape")
    a, b = abs(sum(map(area, got))), abs(sum(map(area, want)))
    if abs(a / b - 1) > 5e-4:
        out.append(f"the ink is {100 * (a / b - 1):+.3f} % off")
    return sorted(set(out))


def logos_on(shapes, names):
    """The logos among the shapes of a page, as "full black" and so on. A logo in another colour, or one
    that is not the artwork, has another name or none. `names`: {colour as written in the file: its name}."""
    out = []
    for colour, d in shapes:
        n = d.count("M")
        if n not in (10, 30):
            continue
        which = "name" if n == 10 else "full"
        cs = contours(d, 16)
        x0, y0 = min(box(c)[0] for c in cs), min(box(c)[1] for c in cs)
        w = max(box(c)[2] for c in cs) - x0
        moved = art.place(" ".join(re.findall(r"[MLCZ]|-?[0-9.]+", d)), 1, -x0, -y0)
        if not same_shape(moved, which, w):
            out.append(f"{which} {names.get(colour, colour)}")
    return out


def painted(shapes, w, ys):
    """{y: the number of the topmost shape at the middle of each of the w pixels, 0 for none}, at heights ys."""
    ys, cross = sorted(ys), {}
    for n, d in enumerate(shapes, 1):
        for c in contours(d, 16):
            for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]):
                turn = 1 if y1 > y0 else -1
                lo, hi = (y0, y1) if turn > 0 else (y1, y0)
                for i in range(bisect.bisect_left(ys, lo), bisect.bisect_left(ys, hi)):
                    cross.setdefault((ys[i], n), []).append((x0 + (ys[i] - y0) * (x1 - x0) / (y1 - y0), turn))
    rows = {y: bytearray(2 * w) for y in ys}
    for (y, n) in sorted(cross):
        wind = 0
        for (x, turn), (after, _) in zip(sorted(cross[y, n]), sorted(cross[y, n])[1:] + [(0, 0)]):
            wind += turn
            if wind:
                a, b = (max(0, min(w, int(v + 0.5))) for v in (x, after))
                rows[y][2 * a:2 * b] = n.to_bytes(2, "big") * max(0, b - a)
    return {y: [v[i] << 8 | v[i + 1] for i in range(0, 2 * w, 2)] for y, v in rows.items()}


def shows(rows, ch, w, h, shapes, colours, count=24):
    """The share of pixels in some rows that don't show the shapes. Pixels beside an edge are left out.
    `colours`: what each shape looks like, as bytes; the first one is the ground (None: clear)."""
    picked = sorted({int((i + 0.5) * h / count) for i in range(count)})
    lines = painted(shapes, w, [r + q for r in picked for q in (-0.7, 0.5, 1.7)])
    wrong = seen = 0
    for r in picked:
        a, b, c = (lines[r + q] for q in (-0.7, 0.5, 1.7))
        for x in range(1, w - 1):
            n = b[x]
            if a[x - 1:x + 2] == b[x - 1:x + 2] == c[x - 1:x + 2] == [n] * 3:
                seen += 1
                px, want = rows[r][x * ch:x * ch + ch], colours[n]
                wrong += px[3] > 3 if want is None else (
                    max(abs(p - q) for p, q in zip(px, want)) > 2 or (ch == 4 and px[3] < 252))
    return wrong / max(1, seen)


def rgb(colour):
    return bytes(int(colour[i:i + 2], 16) for i in (1, 3, 5))


# ------------------------------------------------------------- readers
def svg_shapes(root):
    """[(colour, path data)] of the filled shapes. Rectangles and polygons become paths."""
    out = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag == "path":
            out.append((el.get("fill", "").upper(), el.get("d", "")))
        elif tag == "polygon":
            out.append((el.get("fill", "").upper(), "M" + el.get("points", "").replace(",", " ") + "Z"))
        elif tag == "rect":
            x, y, w, h = (float(el.get(a, 0)) for a in ("x", "y", "width", "height"))
            out.append((el.get("fill", "").upper(), f"M{x} {y}L{x + w} {y}L{x + w} {y + h}L{x} {y + h}Z"))
    return out


def ps_shapes(text):
    """([(ink, path data)], problems) of a PDF page or the page of an EPS: operators after their numbers."""
    shapes, bad, nums, d, ink = [], [], [], "", None
    for t in re.findall(r"[^\s\[\]]+", text):
        if re.fullmatch(r"-?(\d+\.?\d*|\.\d+)", t):
            nums.append(t)
            continue
        if t in ("m", "l", "c") and len(nums) == {"m": 2, "l": 2, "c": 6}[t]:
            d += t.upper() + " ".join(nums)
        elif t == "h":
            d += "Z"
        elif t == "k" and len(nums) == 4:
            ink = tuple(float(v) for v in nums)
        elif t in ("f", "f*"):
            shapes.append((ink, d))
            d = ""
        elif t == "cm" and len(nums) == 6:
            if nums[:5] != ["1", "0", "0", "-1", "0"]:     # only the flip of the page is expected
                bad.append("moves or scales the drawing by " + " ".join(nums))
        elif t not in ("q", "Q"):
            bad.append(f"uses the operator {t}")
        nums = []
    return shapes, bad


def pdf_page(data):
    """The drawing of a one-page PDF, as text."""
    ref = re.search(rb"/Contents (\d+) 0 R", data).group(1)
    obj = re.search(rb"\n" + ref + rb" 0 obj\s*<<(.*?)>>\s*stream\r?\n(.*?)endstream", data, re.S)
    return zlib.decompressobj().decompress(obj.group(2)).decode("latin-1")


def dxf_shapes(text):
    """(path data with y down, width, height, unit code, kinds of entity) of a DXF with polylines and splines."""
    v = [s.strip() for s in text.split("\n")]
    pairs = list(zip(v[0::2], v[1::2]))
    head = {name: pairs[i + 1:i + 4] for i, (code, name) in enumerate(pairs) if code == "9"}
    w, h = float(head["$EXTMAX"][0][1]), float(head["$EXTMAX"][1][1])
    d, start = "", pairs.index(("2", "ENTITIES"))
    kind, pts, kinds = None, [], set()
    for code, val in pairs[start + 1:]:
        if code == "0":
            if kind in ("SPLINE", "LWPOLYLINE"):
                p = [f"{x} {h - y:.6f}" for x, y in zip(pts[0::2], pts[1::2])]
                step = 3 if kind == "SPLINE" else 1
                d += "M" + p[0] + "".join("LC"[step == 3] + " ".join(p[i:i + step]) for i in range(1, len(p), step)) + "Z"
            kind, pts = val, []
            if val == "ENDSEC":
                break
            kinds.add(val)
        elif code in ("10", "20"):
            pts.append(float(val))
    return d, w, h, head["$INSUNITS"][0][1], kinds


def png_rows(data):
    """(width, height, channels, rows) of an 8-bit RGB or RGBA PNG."""
    pos, raw = 8, b""
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, lace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or lace or ctype not in (2, 6):
                raise ValueError(f"PNG with depth {depth} and colour type {ctype}")
        elif kind == b"IDAT":
            raw += body
        pos += 12 + n
    ch = 3 if ctype == 2 else 4
    raw, step, rows, prev = zlib.decompress(raw), w * ch, [], bytearray(w * ch)
    for y in range(h):
        f, line = raw[y * (step + 1)], bytearray(raw[y * (step + 1) + 1:(y + 1) * (step + 1)])
        if f == 2 and not any(line):
            line = prev
        elif f == 1:
            for i in range(ch, step):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            line = bytearray([(a + b) & 255 for a, b in zip(line, prev)])
        elif f:
            for i in range(step):
                a, b, c = (line[i - ch] if i >= ch else 0), prev[i], (prev[i - ch] if i >= ch else 0)
                if f == 3:
                    line[i] = (line[i] + (a + b) // 2) & 255
                else:
                    e = a + b - c
                    x, y_, z = abs(e - a), abs(e - b), abs(e - c)
                    line[i] = (line[i] + (a if x <= y_ and x <= z else b if y_ <= z else c)) & 255
        rows.append(line)
        prev = line
    return w, h, ch, rows


# ------------------------------------------------------------- one file
ATTRIBUTES = {"svg": {"width", "height", "viewBox"}, "title": set(), "desc": set(), "g": {"id", "data-name"},
              "path": {"d", "fill"}, "rect": {"x", "y", "width", "height", "fill"}, "polygon": {"points", "fill"}}


def check_svg(rel, raw, fact, allowed):
    out, root = [], ET.fromstring(raw.decode("utf-8"))
    title = root.findtext("{http://www.w3.org/2000/svg}title") or ""
    if title != fact["title"]:
        out.append(f"the title is {title!r}")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ATTRIBUTES:
            out.append(f"contains <{tag}>")
        elif set(el.attrib) - ATTRIBUTES[tag]:
            out.append(f"has the attributes {sorted(set(el.attrib) - ATTRIBUTES[tag])} on <{tag}>")
    view = [float(v) for v in root.get("viewBox", "").split()]
    if len(view) != 4:
        return sorted(set(out)) + ["no viewBox"]
    x, y, w, h = view
    if "logo" in fact:
        ratio = {"icon": 1, "full": 1149.9 / 5426, "name": 714 / 5426}[fact["logo"]]
    else:
        ratio = fact["page"][1] / fact["page"][0]
    if x or y or abs(h - w * ratio) > 0.002 or ("page" in fact and abs(w - fact["page"][0]) > 0.002):
        out.append(f"shows the page {root.get('viewBox')!r}, which is not the whole drawing")
    want = (fact["mm"], fact["mm"] * ratio) if "mm" in fact else (w, h)
    unit = "mm" if "mm" in fact else ""
    for a, v in zip(("width", "height"), want):
        size = root.get(a, "")
        if not re.fullmatch(r"[0-9.]+" + unit, size) or abs(float(size.removesuffix("mm")) - v) > 0.01:
            out.append(f"is {size} {'wide' if a == 'width' else 'tall'}, not {v:g}{unit and ' mm'}")
    shapes = svg_shapes(root)
    extra = {c for c, _ in shapes} - allowed
    if extra:
        out.append(f"colours that are not allowed: {sorted(extra)}")
    if "logo" in fact:
        out += logo_shapes(shapes, fact, w, {c: art.PALETTE[c] for c in ("black", "white")})
    else:
        out += page_logos(shapes, fact, {"#000000": "black", "#FFFFFF": "white"})
    return sorted(set(out))


def page_logos(shapes, fact, names):
    have = logos_on(shapes, names)
    return [] if sorted(have) == sorted(fact["logos"]) else [f"holds the logos {sorted(have)}, not {sorted(fact['logos'])}"]


def logo_shapes(shapes, fact, w, colours):
    """A logo is one shape, or a black tile with one shape on it."""
    out = []
    if fact["logo"] in ("icon", "icon16"):
        if len(shapes) != 2 or shapes[0][0] != colours["black"] or box(contours(shapes[0][1])[0])[2] < w * 0.9999:
            return ["the icon is not one shape on a black tile"]
        shapes = shapes[1:]
    if len(shapes) != 1:
        return [f"{len(shapes)} shapes instead of one"]
    if shapes[0][0] != colours[fact["colour"]]:
        out.append(f"the logo is {shapes[0][0]}, not {fact['colour']}")
    return out + same_shape(shapes[0][1], fact["logo"], w)


def check_print(rel, raw, fact):
    out = []
    if rel.endswith(".pdf"):
        page = re.search(rb"/MediaBox\[([^\]]+)\]", raw).group(1).split()
        title = re.search(rb"/Title\((.*?)\)", raw).group(1).decode("latin-1")
        text = pdf_page(raw)
        if re.search(rb"/(Font|XObject|Shading|Pattern|ColorSpace)\b", raw):
            out.append("holds a font, a picture or a shading")
        if re.search(rb"/(Rotate|CropBox|UserUnit|Annots)\b", raw):
            out.append("turns, crops or scales the page, or has notes on it")
    else:
        if not raw.startswith(b"%!PS-Adobe"):
            return ["starts with a preview picture"]
        ps = raw.decode("latin-1")
        page = re.search(r"%%HiResBoundingBox: (.+)", ps).group(1).split()
        title = re.search(r"%%Title: \((.*)\)", ps).group(1)
        text = ps[ps.index("VCdict begin\nq"):].split("\nend\n")[0].split("\n", 1)[1]
    w, h = float(page[2]) / MM, float(page[3]) / MM
    if [float(v) for v in page[:2]] != [0, 0]:
        out.append("the page doesn't start at 0, 0")
    if title != fact["title"]:
        out.append(f"the title is {title!r}")
    shapes, bad = ps_shapes(text)
    out += bad
    ink = {"black": (0.0, 0.0, 0.0, 1.0), "white": (0.0, 0.0, 0.0, 0.0)}
    extra = {c for c, _ in shapes} - set(ink.values())
    if extra:
        out.append(f"inks that are not pure black or white: {sorted(extra, key=str)}")
    if "page" in fact:
        if max(abs(w - fact["page"][0]), abs(h - fact["page"][1])) > 0.01:
            out.append(f"the page is {w:.3f} x {h:.3f} mm")
        out += page_logos(shapes, fact, {v: k for k, v in ink.items()})
    if "mm" in fact:
        ratio = {"icon": 1, "full": 1149.9 / 5426, "name": 714 / 5426}[fact["logo"]]
        if abs(w - fact["mm"]) > 0.01 or abs(h - fact["mm"] * ratio) > 0.01:
            out.append(f"is {w:.3f} x {h:.3f} mm, not {fact['mm']} x {fact['mm'] * ratio:.3f}")
        out += logo_shapes(shapes, fact, w * MM, ink)
    return out


def check_dxf(raw, fact):
    d, w, h, unit, kinds = dxf_shapes(raw.decode("latin-1"))
    out = [] if unit == "4" else [f"unit code {unit}, and 4 is millimetres"]
    if kinds - {"SPLINE", "LWPOLYLINE", "HATCH"}:
        out.append(f"holds more than outlines: {sorted(kinds - {'SPLINE', 'LWPOLYLINE', 'HATCH'})}")
    tall = fact["mm"] * (1149.9 if fact["logo"] == "full" else 714) / 5426
    if abs(w - fact["mm"]) > 0.01 or abs(h - tall) > 0.01:
        out.append(f"is {w:.3f} mm wide and {h:.3f} tall, not {fact['mm']} and {tall:.3f}")
    return out + same_shape(d, fact["logo"], w)


def check_png(folder, rel, raw, fact):
    w, h = struct.unpack(">II", raw[16:24])
    if (w, h) != tuple(fact["px"]):
        return [f"is {w} x {h} px, not {fact['px'][0]} x {fact['px'][1]}"]
    out = [f"has {len(raw)} bytes, more than {fact['limit']}"] if len(raw) >= fact.get("limit", 1e12) else []
    title = re.search(rb"tEXtTitle\x00(.*?)....(?:tEXt|pHYs|IDAT|iTXt|zTXt)", raw[:3000], re.S)
    size = struct.unpack(">I", raw[title.start() - 4:title.start()])[0] - 6 if title else 0
    title = raw[title.start() + 10:title.start() + 10 + size].decode("latin-1") if title else ""
    if title != fact["title"]:
        out.append(f"the title is {title!r}")
    _, _, ch, rows = png_rows(raw)
    alpha = [r[3::4] for r in rows] if ch == 4 else None
    solid = alpha is None or all(a.count(255) == w for a in alpha)
    if fact["clear"] == solid:
        out.append("has no clear background" if solid else "has a clear background")
    if rel not in GOLD_OK and not all(r[0::ch] == r[1::ch] == r[2::ch] for r in rows):
        out.append("holds a colour, and may hold only black, white and grey")
    if all(r == rows[0] for r in rows):
        out.append("shows nothing")
    black, white = b"\0\0\0", b"\xff\xff\xff"
    if "drawing" in fact:                          # the same picture as its SVG
        root = ET.parse(os.path.join(folder, *fact["drawing"].split("/"))).getroot()
        k, shapes = w / float(root.get("viewBox").split()[2]), svg_shapes(root)
        ds = [art.place(" ".join(re.findall(r"[MLCZ]|-?[0-9.]+", d)), k) for _, d in shapes]
        off = shows(rows, ch, w, h, ds, [white] + [rgb(c) for c, _ in shapes])
        if off > 0.001:
            out.append(f"is not the picture in {fact['drawing']}: {100 * off:.1f} % of the points differ")
    if "at" in fact:                               # the logo of a card, and something written under it
        x, y, wide, which = fact["at"]
        x0, y0, x1, y1 = art.BOX[which]
        d, _, tall = art.art(which, wide / (x1 - x0), 0, 0)
        crop = [r[x * ch:(x + wide) * ch] for r in rows[y:y + int(tall)]]
        if shows(crop, ch, wide, int(tall), [d], [black, white]) > 0.001:
            out.append("the white logo is not in its place")
        if not any(max(r) > 250 for r in rows[y + int(tall) + 40:]):
            out.append("has no words under the logo")
    if "logo" not in fact:
        return out
    d, ink = artwork(fact["logo"], w), white if fact["colour"] == "white" else black
    off = shows(rows, ch, w, h, [d], [None if fact["clear"] else black, ink])
    if off > 0.001:
        out.append(f"is not the {fact['colour']} artwork: {100 * off:.1f} % of the points differ")
    cs = contours(d)
    cover = sum(map(sum, alpha if fact["clear"] and not solid else [r[0::ch] for r in rows])) / 255
    want = abs(sum(map(area, cs)))
    if abs(cover / want - 1) > (0.03 if w <= 64 else 0.005):
        out.append(f"the ink covers {100 * (cover / want - 1):+.2f} % against the artwork")
    return out


# In two halves each, so that this file doesn't find itself.
PRIVATE = re.compile(rb"[A-Za-z]:[\\/]+" + rb"Users\b|App" + rb"Data|/home/" + rb"\w|/Users/" + rb"\w")
CREDIT = re.compile("co-authored" + "-by|generated" + " with|chat" + "gpt|clau" + "de|copi" + "lot", re.I)
EMAIL = re.compile(r"[\w.+-]+@(?!2x\b)[\w-]+\.\w+")


def unpacked(rel, raw):
    """The bytes of a file, and everything compressed inside it."""
    yield raw
    if raw[:2] == b"\x1f\x8b":
        inner = gzip.decompress(raw)
        yield inner
        if b"VCBLOBS" in inner:                    # a large document keeps its PDF copy behind the text
            yield from unpacked("x.pdf", inner[inner.index(b"VCBLOBS"):])
        for m in re.finditer(rb'"data":"([A-Za-z0-9+/=]+)"', inner):
            yield from unpacked("x.pdf", base64.b64decode(m.group(1)))
    if rel.endswith(".pdf"):
        for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
            try:
                yield zlib.decompressobj().decompress(m.group(1))
            except zlib.error:
                yield m.group(1)
    if rel.endswith(".eps"):
        m = re.search(rb"BeginData: native\n(.*?)~>", raw, re.S)
        if m:
            yield zlib.decompress(base64.a85decode(re.sub(rb"(?m)^% ?|\s", b"", m.group(1))), 47)


def check_file(job):
    """(path, [what is wrong]) of one file."""
    folder, rel, fact, allowed = job
    with open(os.path.join(folder, *rel.split("/")), "rb") as f:
        raw = f.read()
    out, ext = [], rel.rsplit(".", 1)[-1]
    try:
        if ext == "svg":
            out = check_svg(rel, raw, fact, allowed)
            if CREDIT.search(raw.decode("utf-8")) or EMAIL.search(raw.decode("utf-8")):
                out.append("holds an e-mail address or a credit to a writing tool")
        elif ext in ("pdf", "eps"):
            out = check_print(rel, raw, fact)
        elif ext == "dxf":
            out = check_dxf(raw, fact)
        elif ext == "png":
            out = check_png(folder, rel, raw, fact)
        elif ext == "vectorcraft":
            title = re.search(rb'"title":"([^"]*)"', gzip.decompress(raw)).group(1).decode("utf-8")
            if title != fact["title"]:
                out.append(f"the title is {title!r}")
        else:
            text = raw.decode("utf-8")
            if "\r" in text:
                out.append("has Windows line endings")
            if GOLD.lower() in text.lower() and rel not in GOLD_OK:
                out.append("names the gold, and is not in GOLD_OK")
            if re.search("[\u0130\u0131]", text):
                out.append("holds a dotted capital I or a dotless i")
            if CREDIT.search(text) or EMAIL.search(text):
                out.append("holds an e-mail address or a credit to a writing tool")
            out += check_values(rel, text)
            if ext == "md":
                out += check_words(os.path.join(folder, *rel.split("/")), text)
        if any(PRIVATE.search(part) for part in unpacked(rel, raw)):
            out.append("holds a path of somebody's computer")
    except Exception as e:                         # a file that can't be read is a failure, never a skip
        out.append(f"can't be read: {type(e).__name__} {e}")
    return rel, out


def check_values(rel, text):
    """The values that a text repeats from the artwork module, and the licence."""
    p, out = art.PALETTE, []
    inks = {n: [round(100 * v[q]) for q in "cmyk"] for n, v in art.INK.items()}
    if rel == "tokens/pactolus.css":
        have = dict(re.findall(r"--pactolus-([a-z-]+): (#\w+);", text))
        if have != {("signal-gold" if n == "gold" else n): v for n, v in p.items()}:
            out.append("names other colours than the palette")
    elif rel == "tokens/tokens.json":
        data = json.loads(text)
        if data["name"] != NAME or data["colour"] != p or data["inkCmykPercent"] != inks:
            out.append("has another name, other colours or other inks than the artwork module")
    elif rel == "figures/pactolus.mplstyle":
        have = re.findall(r"^([a-z.]*color|[a-z.]*facecolor): (\w+)$", text, re.M)
        ground = {"figure.facecolor", "savefig.facecolor", "axes.facecolor"}
        if len(have) != 8 or any(v != ("FFFFFF" if n in ground else "000000") for n, v in have) or \
                "cycler('color', ['000000', '444444']) + cycler('linestyle', ['-', '--'])" not in text:
            out.append("is not black and grey on white")
    elif rel == "README.md":
        have = {n.lower().replace("signal ", ""): (v, i) for n, v, i in re.findall(r"^\| \**([\w ]+?)\** \| `(#\w+)` \| ([^|]+?) \|", text, re.M)}
        if have != {n: (v, " / ".join(map(str, inks[n])) if n in inks else "Screen only") for n, v in p.items()}:
            out.append("has a colour table that is not the palette")
        if set(re.findall(r"\bCC BY[\w-]*", text)) != {"CC BY-ND"}:
            out.append("names another licence than CC BY-ND")
    elif rel == "pcb/README.md":
        for which, mm, thin in re.findall(r"`pactolus-(\w+)-(\d+)mm` \|.*\| ([\d.]+) mm \|$", text, re.M):
            if abs(art.THINNEST["line" if which == "full" else "name"] * int(mm) / art.WIDTH - float(thin)) > 6e-4:
                out.append(f"has a wrong thinnest stroke for {which} at {mm} mm")
    elif rel == "LICENSE-BRAND.md":
        head, _, legal = text.partition("```text\n")
        if hashlib.sha256(legal.encode()).hexdigest() != LICENCE or "**Creative Commons Attribution-NoDerivatives 4.0 International**" not in head:
            out.append("is not the licence CC BY-ND 4.0, word for word")
    return out


def check_words(path, text):
    """Alt texts spell the name, and links lead to a file."""
    out = []
    for alt in re.findall(r"!\[([^\]]*)\]", text) + re.findall(r'<img[^>]*\balt="([^"]*)"', text):
        if NAME not in alt:
            out.append(f"alt text without the name: {alt!r}")
    if len(re.findall(r"<img\b", text)) != len(re.findall(r'<img[^>]*\balt="', text)):
        out.append("a picture without alt text")
    if re.search(r'dark\)" srcset="[^"]*-black\.|<img src="[^"]*-white\.', text):
        out.append("the black logo is on dark pages, or the white one on light pages")
    for wrong in re.findall(r"(?i)\bpa[ck]to[l]+us\s+micro\w*", text):
        if wrong != NAME:
            out.append(f"the name is spelled {wrong!r}")
    links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|srcset|href)="([^"\s]+)', text)
    for link in links:
        if not re.match(r"[a-z]+:|#", link) and not os.path.exists(os.path.join(os.path.dirname(path), link.split("#")[0])):
            out.append(f"a link that leads nowhere: {link}")
    return out


# ------------------------------------------------------------- the whole kit
def check_contrast(say):
    p, out = art.PALETTE, []
    for a, b, need, use in (("black", "white", 4.5, "text"), ("white", "black", 4.5, "text on black"), ("grey", "white", 4.5, "second-level text"),
                            ("black", "gold", 4.5, "text on the main button"), ("black", "paper", 4.5, "logo on a quiet panel"),
                            ("gold", "black", 3, "the signal on black")):
        r = contrast(p[a], p[b])
        say(f"  {a} on {b}: {r:.2f} : 1, needs {need} ({use})")
        if r < need:
            out.append(f"contrast of {a} on {b} is {r:.2f}, and needs {need}")
    for a, b, why in (("gold", "white", "the square and the button: black words always stand beside or on them, so gold never carries a meaning alone"),
                      ("rule", "white", "hairlines and frames: decoration, and nothing is lost without them")):
        say(f"  {a} on {b}: {contrast(p[a], p[b]):.2f} : 1, exempt from 3 ({why})")
    return out


def check(folder, pool, cache, say=print):
    """Every failure of the kit in `folder`, as a list of sentences."""
    fails = []
    for what, text in (("NAME + LINE", art.NAME + art.LINE), ("icon", art.icon()), ("icon at 16 px", art.ICON16)):
        if hashlib.sha256(text.encode()).hexdigest() != LOCKED[what]:
            fails.append(f"tools/pactolus_art.py: the locked artwork was changed ({what})")
    want = expected()
    with open(os.path.join(HERE, "pactolus_art.py"), "rb") as f, open(os.path.join(folder, "tools", "pactolus_art.py"), "rb") as g:
        if f.read() != g.read():                   # this check uses its own copy
            fails.append("tools/pactolus_art.py is not the one this check uses")
    have = {os.path.relpath(os.path.join(d, f), folder).replace(os.sep, "/")
            for d, sub, files in os.walk(folder) for f in files}
    have.discard("manifest.json")
    with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as f:
        listed = json.load(f)["files"]
    for a, b, words in ((want, have, "is missing"), (have, want, "should not be here"), (have, listed, "is not in the manifest"),
                        (listed, have, "is in the manifest, and does not exist")):
        fails += [f"{rel} {words}" for rel in sorted(set(a) - set(b))]
    jobs, total = [], 0
    for rel in sorted(have & set(want)):
        p = os.path.join(folder, *rel.split("/"))
        size = os.path.getsize(p)
        total += size
        entry = listed.get(rel, {})
        if entry and entry["bytes"] != size:
            fails.append(f"{rel} has {size} bytes, and the manifest says {entry['bytes']}")
        colours = set(entry.get("colours", ()))
        palette = MODULE if rel == "templates/module-drawing.svg" else set(art.PALETTE.values())
        if rel.startswith("source/"):
            palette = palette | MODULE
        elif GOLD in colours and rel not in GOLD_OK:
            fails.append(f"{rel}: the manifest allows gold, and GOLD_OK does not")
        if colours - palette:
            fails.append(f"{rel}: the manifest allows colours outside the palette: {sorted(colours - palette)}")
        with open(p, "rb") as f:
            finger = hashlib.sha256(f.read()).hexdigest()
        if entry and entry["sha256"] != finger:
            fails.append(f"{rel} was changed after the manifest was written")
        key = (rel, finger, tuple(sorted(colours)))
        jobs.append((key, (folder, rel, want[rel], colours)))
    todo = [(k, j) for k, j in jobs if k not in cache]
    for (k, _), (_, out) in zip(todo, pool.map(check_file, [j for _, j in todo], chunksize=1)):
        if not k[0].endswith(".md"):               # a document also depends on the files it links to
            cache[k] = out
        fails += [f"{k[0]} {o}" for o in out]
    fails += [f"{k[0]} {o}" for k, j in jobs if (k, j) not in todo for o in cache[k]]
    if total > 15e6:
        fails.append(f"the kit has {total} bytes, more than 15 MB")
    say(f"{len(jobs)} files, {total / 1e6:.1f} MB")
    fails += check_contrast(say)
    page = os.path.join(os.path.dirname(folder), "profile", "README.md")
    if os.path.exists(page):
        with open(page, encoding="utf-8") as f:
            text = f.read()
        fails += [f"profile/README.md {o}" for o in check_words(page, text)]
        if not re.match(r'<picture>\s*<source [^>]*srcset="\.\./brand/svg/pactolus-full-white\.svg">\s*'
                        r'<img src="\.\./brand/svg/pactolus-full-black\.svg"', text):
            fails.append("profile/README.md doesn't start with the logo")
        say("the organisation page was checked too")
    else:
        say("no organisation page beside this folder: not checked")
    return fails


# ------------------------------------------------------------- planted faults
def png_write(w, h, rows):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    data = zlib.compress(b"".join(b"\0" + bytes(r) for r in rows))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", data) + chunk(b"IEND", b"")


def without_hole(raw):
    """The SVG of the name without the hole of the P, its second contour."""
    s = raw.decode()
    a = s.index(' d="') + 4
    b = s.index('"', a)
    parts = s[a:b].split("Z")
    return (s[:a] + "Z".join(parts[:1] + parts[2:]) + s[b:]).encode()


def turned_hole(raw):
    """The same hole, kept but turned the same way as its letter: some programs then fill it."""
    s = raw.decode()
    a = s.index(' d="') + 4
    b = s.index('"', a)
    parts = s[a:b].split("Z")
    pts = [f"{x:.3f} {y:.3f}" for x, y in contours(parts[1].strip() + "Z")[0]]
    return (s[:a] + "Z".join(parts[:1] + [" M" + " L".join(reversed(pts)) + " "] + parts[2:]) + s[b:]).encode()


def stretched(d):
    """The same path, 2 % wider and no taller."""
    out, across = [], True
    for t in re.findall(r"[MLCZ]|-?[0-9.]+", d):
        if t in "MLCZ":
            across = True
        else:
            t, across = (f"{float(t) * 1.02:.3f}" if across else t), not across
        out.append(t)
    return " ".join(out)


def repaint(raw, colour):
    w, h, _, rows = png_rows(raw)
    return png_write(w, h, [b"".join(bytes(colour) + r[i + 3:i + 4] for i in range(0, 4 * w, 4)) for r in rows])


def mirrored(raw):
    w, h, ch, rows = png_rows(raw)
    return png_same(raw, w, h, [b"".join(r[i:i + ch] for i in range(ch * (w - 1), -1, -ch)) for r in rows], ch)


def upside_down(raw):
    w, h, ch, rows = png_rows(raw)
    return png_same(raw, w, h, rows[::-1], ch)


def png_same(raw, w, h, rows, ch):
    """A PNG with other pixels and the same title."""
    new = png_write(w, h, rows if ch == 4 else [b"".join(bytes(r[i:i + 3]) + b"\xff" for i in range(0, 3 * w, 3)) for r in rows])
    a = raw.index(b"tEXtTitle") - 4
    size = struct.unpack(">I", raw[a:a + 4])[0]
    return new[:33] + raw[a:a + 12 + size] + new[33:]


def on_white(raw):
    w, h, _, rows = png_rows(raw)
    return png_write(w, h, [b"".join(bytes([255 - a] * 3 + [255]) for a in r[3::4]) for r in rows])


def gold_pdf(raw):
    """The PDF logo in gold ink. The new drawing keeps its place, and a PDF reader finds it by its number."""
    ref = re.search(rb"/Contents (\d+) 0 R", raw).group(1)
    m = re.search(rb"\n" + ref + rb" 0 obj\s*<<.*?>>\s*stream\r?\n(.*?)endstream", raw, re.S)
    text = zlib.decompressobj().decompress(m.group(1)).replace(b"0 0 0 1 k", b"0.03 0.3 1 0 k")
    return raw[:m.start(1)] + zlib.compress(text) + b"\n" + raw[m.end(1):]


FAULTS = (  # what, file, change (None deletes the file), words that the report must hold
    ("a gold logo (SVG)", "svg/pactolus-full-black.svg", lambda b: b.replace(b"#000000", b"#f2b600"), "colours that are not allowed"),
    ("a gold logo (PNG)", "png/pactolus-name-black-512.png", lambda b: repaint(b, (242, 182, 0)), "holds a colour"),
    ("a gold logo (PDF)", "pdf/pactolus-name-black.pdf", gold_pdf, "inks that are not pure"),
    ("a gold logo (EPS)", "eps/pactolus-full-black.eps", lambda b: b.replace(b"\n0 0 0 1 k", b"\n0.03 0.3 1 0 k"), "inks that are not pure"),
    ("a filled hole (SVG)", "svg/pactolus-name-black.svg", without_hole, "9 contours"),
    ("a hole that turns the wrong way (SVG)", "svg/pactolus-name-white.svg", turned_hole, "turns the wrong way"),
    ("a wrong size (PNG)", "web/avatar-500.png", "web/app-icon-512.png", "is 512 x 512 px"),
    ("a wrong size (circuit board, DXF)", "pcb/pactolus-full-20mm.dxf", "pcb/pactolus-full-25mm.dxf", "is 25.000 mm wide"),
    ("a wrong size (circuit board, SVG)", "pcb/pactolus-name-10mm.svg", lambda b: b.replace(b'width="10mm"', b'width="10.02mm"'), "is 10.02mm wide"),
    ("a logo without a clear background", "png/pactolus-full-black-512.png", on_white, "no clear background"),
    ("a missing file", "svg/pactolus-icon.svg", None, "is missing"),
    ("the letter P as the icon", "web/favicon.svg", lambda b: b.replace(
        re.search(rb' d="([^"]+)"', b).group(1), art.place(art.NAME[:art.NAME.index("M576")], 0.5, 100, 430).encode()), "2 contours"),
    ("a stretched logo (SVG)", "svg/pactolus-icon.svg", lambda b: re.sub(
        rb' d="([^"]+)"', lambda m: b' d="' + stretched(m.group(1).decode()).encode() + b'"', b), "out of place"),
    ("a mirrored logo (PNG)", "png/pactolus-name-white-512.png", mirrored, "is not the white artwork"),
    ("an avatar upside down", "web/avatar-500.png", upside_down, "is not the white artwork"),
    ("a cropped logo (SVG)", "svg/pactolus-full-white.svg", lambda b: b.replace(b'viewBox="0 0 2048', b'viewBox="0 0 1500'), "not the whole drawing"),
    ("a hidden logo (SVG)", "svg/pactolus-name-black.svg", lambda b: b.replace(b"<path ", b'<path display="none" '), "has the attributes"),
    ("a gold logo in the website header", "templates/website-header.svg", lambda b: re.sub(
        rb'(<path d="[^"]{2000,}" fill=")#000000', rb"\1#F2B600", b, count=1), "holds the logos ['name #F2B600']"),
    ("a card with the picture of another", "web/social-card-spdr.png", "web/social-card-keyway.png", "the title is 'Keyway"),
    ("a guide picture that is not its drawing", "guide/type.png", upside_down, "is not the picture in"),
    ("a source of another file", "source/favicon.vectorcraft", "source/type.vectorcraft", "the title is 'Type"),
    ("a turned page (PDF)", "pdf/pactolus-icon.pdf", lambda b: b.replace(b"/MediaBox", b"/Rotate 90/MediaBox"), "turns, crops"),
    ("words on a circuit-board file (DXF)", "pcb/pactolus-name-15mm.dxf", lambda b: re.sub(
        rb"(ENTITIES\r?\n)", rb"\1  0\n" + rb"TEXT\n  1\nhello\n", b), "more than outlines"),
    ("a wrong token", "tokens/pactolus.css", lambda b: b.replace(b"#444444", b"#555555"), "other colours"),
    ("another licence", "LICENSE-BRAND.md", lambda b: b.replace(b"NoDerivatives", b"ShareAlike"), "is not the licence"),
    ("a wrong thinnest stroke", "pcb/README.md", lambda b: b.replace(b"0.145 mm", b"0.158 mm"), "wrong thinnest stroke"),
    ("black and white logos swapped", "README.md", lambda b: b.replace(b'srcset="svg/pactolus-full-white', b'srcset="svg/pactolus-full-black'), "on dark pages"),
    ("an e-mail address", "README.md", lambda b: b + b"\nsomebody" + b"@example.org\n", "an e-mail address"),
    ("an e-mail address (SVG)", "web/favicon.svg", lambda b: b.replace(b"</desc>", b" somebody" + b"@example.org</desc>"), "an e-mail address"),
    ("a wrong name in a title", "svg/pactolus-full-white.svg", lambda b: b.replace(b"<title>Pactolus M", b"<title>Paktolus M"), "the title is"),
    ("live text", "templates/website-header.svg", lambda b: b.replace(b"</svg>", b'<text x="9" y="9">hi</text></svg>'), "contains <text>"),
    ("a path of a computer", "pcb/README.md", lambda b: b + b"\nC:/" + b"Users/somebody\n", "path of somebody"),
)


def self_test(folder, pool):
    """Plant each fault in a copy, tell the manifest its new size and fingerprint, and see that the check finds it."""
    cache, bad = {}, 0
    with tempfile.TemporaryDirectory() as tmp:
        kit = os.path.join(tmp, "brand")
        shutil.copytree(folder, kit)
        first = check(kit, pool, cache, say=lambda s: None)
        if first:
            print("The kit itself fails, so planted faults would prove nothing:", *first, sep="\n  ")
            return 1
        man = os.path.join(kit, "manifest.json")
        with open(man, encoding="utf-8") as f:
            listed = f.read()
        for what, rel, change, words in FAULTS:
            p = os.path.join(kit, *rel.split("/"))
            with open(p, "rb") as f:
                good = f.read()
            if change is None:
                os.remove(p)
            else:
                if isinstance(change, str):
                    with open(os.path.join(kit, *change.split("/")), "rb") as f:
                        new = f.read()
                else:
                    new = change(good)
                with open(p, "wb") as f:
                    f.write(new)
                data = json.loads(listed)
                data["files"][rel].update(bytes=len(new), sha256=hashlib.sha256(new).hexdigest())
                with open(man, "w", encoding="utf-8") as f:
                    json.dump(data, f)
            found = [s for s in check(kit, pool, cache, say=lambda s: None) if s.startswith(rel) and words in s]
            changed = change is None or new != good
            print(("found   " if found and changed else "MISSED  ") + what + (": " + found[0] if found else ""))
            bad += not (found and changed)
            with open(p, "wb") as f:
                f.write(good)
            with open(man, "w", encoding="utf-8", newline="\n") as f:
                f.write(listed)
        if check(kit, pool, cache, say=lambda s: None):
            print("MISSED  the repaired copy should pass again")
            bad += 1
    print(f"{len(FAULTS) - bad} of {len(FAULTS)} planted faults found")
    return 1 if bad else 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    folder = os.path.abspath(args[0]) if args else os.path.dirname(HERE)
    with multiprocessing.Pool(min(8, os.cpu_count() or 1)) as pool:
        if "--self-test" in sys.argv:
            sys.exit(self_test(folder, pool))
        fails = check(folder, pool, {})
    if fails:
        print(f"{len(fails)} problems:", *fails, sep="\n  ")
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
