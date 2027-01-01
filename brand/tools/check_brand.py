# SPDX-License-Identifier: Apache-2.0
"""Check the Pactolus Microelectronics brand kit. Standard library only, and no VectorCraft.

Usage, from the repository root:
    python -I brand/tools/check_brand.py                  check the kit this script belongs to
    python -I brand/tools/check_brand.py <folder>         check a kit in another folder
    python -I brand/tools/check_brand.py --self-test      plant faults in a copy, and see each one found

It reads the finished files, and it has its own list of what must exist (expected()), so a mistake in
the build can't excuse itself through the manifest. What it checks:
  1. The folder, the manifest and the list below name the same files, and every size in bytes fits.
  2. Every SVG has a title and a viewBox, no live text, picture, link, gradient, filter or opacity,
     and only its allowed colours.
  3. Every logo in SVG, PDF, EPS and DXF is the locked artwork: each contour in its place, turning the
     right way (so every hole is open and nothing is mirrored), and the ink within 0.05 %.
  4. PDF and EPS logos use pure black or white ink. Files with a real size have it, within 0.01 mm.
  5. Every PNG has its exact size. Logos have a clear background, and everything else has none.
  6. Gold is only in the files listed in GOLD_OK, and in no logo.
  7. Text reaches a contrast of 4.5 : 1 and graphics 3 : 1, with two exemptions that are printed.
  8. The name is spelled right in every title and alt text, and links in the documents lead to a file.
  9. No file holds a path of somebody's computer.
Exits 1 when anything fails, after printing all of it. It proves nothing about how another program
shows the files, or about a printed or manufactured result.
"""
import base64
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
CARDS = ("organisation", "ddr4-udimm", "spdr", "open-fast-profile", "keyway", "ofp-studio")
SHEETS = {"brand-board": (2400, 1662), "construction": (1600, 1240), "clear-space": (1600, 900),
          "smallest-sizes": (1600, 860), "colours": (1600, 1240), "type": (1600, 1180), "gold-rule": (1600, 1260)}
GOLD_OK = {"templates/website-header.svg", "tokens/pactolus.css", "tokens/tokens.json", "README.md",
           "figures/build_demo.py", "figures/demo.png", "tools/pactolus_art.py", "tools/check_brand.py"} | {
    f"guide/{s}.{x}" for s in ("brand-board", "colours", "gold-rule") for x in ("svg", "png")}
MODULE = {"#E9E9E9", "#141516", "#E2B24C", "#F2F2F2", "#2A2C2E", "#8A8D90", "#C9A35A", "#8B8271", "#FFFFFF"}


# ------------------------------------------------------------- what must exist
def expected():
    """{path: facts}. Facts: logo (which artwork), colour, mm (real width), px (size), clear (background)."""
    e, src = {}, []
    for which, ratio in (("full", 1149.9 / 5426), ("name", 714 / 5426)):
        for colour in ("black", "white"):
            s = f"pactolus-{which}-{colour}"
            e[f"svg/{s}.svg"] = dict(logo=which, colour=colour)
            for x in ("pdf", "eps"):
                e[f"{x}/{s}.{x}"] = dict(logo=which, colour=colour, mm=100)
            for w in (512, 1024, 2048, 4096):
                e[f"png/{s}-{w}.png"] = dict(logo=which, colour=colour, px=(w, round(w * ratio)), clear=True)
            src += [s, s + "-print"]
        for mm in ((20, 25, 30) if which == "full" else (10, 15, 20)):
            s = f"pactolus-{which}-{mm}mm"
            for x in ("svg", "dxf"):
                e[f"pcb/{s}.{x}"] = dict(logo=which, colour="black", mm=mm)
            src.append(s)
    icon = dict(logo="icon", colour="white")
    e["svg/pactolus-icon.svg"] = e["web/favicon.svg"] = icon
    e["pdf/pactolus-icon.pdf"] = e["eps/pactolus-icon.eps"] = dict(icon, mm=30)
    for stem, sizes in (("png/pactolus-icon", (64, 128, 256, 512, 1024)), ("web/favicon", (32, 48)),
                        ("web/app-icon", (180, 192, 512)), ("web/avatar", (500, 1024))):
        for w in sizes:
            e[f"{stem}-{w}.png"] = dict(icon, px=(w, w), clear=False)
    e["web/favicon-16.png"] = dict(logo="icon16", colour="white", px=(16, 16), clear=False)
    e["web/profile-header.svg"] = {}
    e["web/profile-header.png"] = dict(px=(1280, 320), clear=False)
    e["web/profile-header@2x.png"] = dict(px=(2560, 640), clear=False)
    for c in CARDS:
        e[f"web/social-card-{c}.png"] = dict(px=(1280, 640), clear=False, limit=10 ** 6)
    for s, px in SHEETS.items():
        e[f"guide/{s}.svg"], e[f"guide/{s}.png"] = {}, dict(px=px, clear=False)
    e["templates/design-guide-cover.pdf"] = dict(page=(210, 297))
    e["templates/website-header.svg"], e["templates/module-drawing.svg"] = {}, {}
    e["figures/demo.png"] = dict(px=(1600, 900), clear=False)
    src += ["pactolus-icon", "pactolus-icon-print", "favicon", "favicon-16", "avatar", "profile-header",
            "design-guide-cover", "website-header", "module-drawing", *SHEETS, *(f"social-card-{c}" for c in CARDS)]
    for s in src:
        e[f"source/{s}.vectorcraft"] = {}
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
    """(path data with y down, width, height, unit code) of a DXF with polylines and cubic splines."""
    v = [s.strip() for s in text.split("\n")]
    pairs = list(zip(v[0::2], v[1::2]))
    head = {name: pairs[i + 1:i + 4] for i, (code, name) in enumerate(pairs) if code == "9"}
    w, h = float(head["$EXTMAX"][0][1]), float(head["$EXTMAX"][1][1])
    d, start = "", pairs.index(("2", "ENTITIES"))
    kind, pts = None, []
    for code, val in pairs[start + 1:]:
        if code == "0":
            if kind in ("SPLINE", "LWPOLYLINE"):
                p = [f"{x} {h - y:.6f}" for x, y in zip(pts[0::2], pts[1::2])]
                step = 3 if kind == "SPLINE" else 1
                d += "M" + p[0] + "".join("LC"[step == 3] + " ".join(p[i:i + step]) for i in range(1, len(p), step)) + "Z"
            kind, pts = val, []
            if val == "ENDSEC":
                break
        elif code in ("10", "20"):
            pts.append(float(val))
    return d, w, h, head["$INSUNITS"][0][1]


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
def check_svg(rel, raw, fact, allowed):
    text, out = raw.decode("utf-8"), []
    root = ET.fromstring(text)
    title = root.findtext("{http://www.w3.org/2000/svg}title") or ""
    if NAME not in title:
        out.append(f"the title is {title!r}")
    if not root.get("viewBox"):
        return out + ["no viewBox"]
    tags = {el.tag.split("}")[-1] for el in root.iter()}
    other = sorted(tags - {"svg", "title", "desc", "g", "path", "rect", "polygon"})
    if other:
        out.append(f"contains {other}")
    for el in root.iter():
        for a in el.attrib:
            if a.split("}")[-1] in ("href", "opacity", "fill-opacity", "stroke", "stroke-opacity", "filter", "mask", "transform", "style",
                                    "clip-path", "class"):
                out.append(f"has the attribute {a.split('}')[-1]}")
    shapes = svg_shapes(root)
    extra = {c for c, _ in shapes} - allowed
    if extra:
        out.append(f"colours that are not allowed: {sorted(extra)}")
    if "logo" in fact:
        w = float(root.get("viewBox").split()[2])
        out += logo_shapes(shapes, fact, w, {c: art.PALETTE[c] for c in ("black", "white")})
    if "mm" in fact:
        size = root.get("width", "")
        if not size.endswith("mm") or abs(float(size[:-2]) - fact["mm"]) > 0.01:
            out.append(f"is {size} wide, not {fact['mm']} mm")
    return out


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
    else:
        if not raw.startswith(b"%!PS-Adobe"):
            return ["starts with a preview picture"]
        ps = raw.decode("latin-1")
        page = re.search(r"%%HiResBoundingBox: (.+)", ps).group(1).split()
        title = re.search(r"%%Title: \((.*)\)", ps).group(1)
        text = ps[ps.index("VCdict begin\nq"):].split("\nend\n")[0].split("\n", 1)[1]
    w, h = float(page[2]) / MM, float(page[3]) / MM
    if NAME not in title:
        out.append(f"the title is {title!r}")
    shapes, bad = ps_shapes(text)
    out += bad
    ink = {"black": (0.0, 0.0, 0.0, 1.0), "white": (0.0, 0.0, 0.0, 0.0)}
    extra = {c for c, _ in shapes} - set(ink.values())
    if extra:
        out.append(f"inks that are not pure black or white: {sorted(extra, key=str)}")
    if "page" in fact and max(abs(w - fact["page"][0]), abs(h - fact["page"][1])) > 0.01:
        out.append(f"the page is {w:.3f} x {h:.3f} mm")
    if "mm" in fact:
        if abs(w - fact["mm"]) > 0.01:
            out.append(f"is {w:.3f} mm wide, not {fact['mm']}")
        out += logo_shapes(shapes, fact, w * MM, ink)
    return out


def check_dxf(raw, fact):
    d, w, h, unit = dxf_shapes(raw.decode("latin-1"))
    out = [] if unit == "4" else [f"unit code {unit}, and 4 is millimetres"]
    if abs(w - fact["mm"]) > 0.01:
        out.append(f"is {w:.3f} mm wide, not {fact['mm']}")
    return out + same_shape(d, fact["logo"], w)


def check_png(rel, raw, fact):
    w, h = struct.unpack(">II", raw[16:24])
    if (w, h) != tuple(fact["px"]):
        return [f"is {w} x {h} px, not {fact['px'][0]} x {fact['px'][1]}"]
    out = [f"has {len(raw)} bytes, more than {fact['limit']}"] if len(raw) >= fact.get("limit", 1e12) else []
    _, _, ch, rows = png_rows(raw)
    alpha = [r[3::4] for r in rows] if ch == 4 else None
    solid = alpha is None or all(a.count(255) == w for a in alpha)
    if not fact["clear"] and not solid:
        out.append("has a clear background")
    if rel not in GOLD_OK and not all(r[0::ch] == r[1::ch] == r[2::ch] for r in rows):
        out.append("holds a colour, and may hold only black, white and grey")
    if "logo" not in fact:
        return out
    if fact["clear"]:
        if solid:
            return out + ["has no clear background"]
        level = 255 if fact["colour"] == "white" else 0
        if any(v != level for r, a in zip(rows, alpha) for v, q in zip(r[0::4], a) if q == 255):
            out.append(f"the logo is not {fact['colour']}")
        cover = sum(map(sum, alpha)) / 255
    else:
        cover = sum(sum(r[0::ch]) for r in rows) / 255
    d = artwork(fact["logo"], w)
    cs = contours(d)
    want = abs(sum(map(area, cs)))
    if abs(cover / want - 1) > (0.03 if w <= 64 else 0.005):
        out.append(f"the ink covers {100 * (cover / want - 1):+.2f} % against the artwork")
    sign = sum(map(area, cs))
    for c in cs:
        if area(c) * sign < 0:
            x0, y0, x1, y1 = box(c)
            x, y = int((x0 + x1) / 2), int(y0 + (y1 - y0) * 0.6)
            if (alpha[y][x] if fact["clear"] else rows[y][x * ch]) > 60:
                out.append("a hole is filled")
    return out


PRIVATE = re.compile(rb"[A-Za-z]:[\\/]+" + rb"Users\b|App" + rb"Data|/home/" + rb"\w|/Users/" + rb"\w")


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
        elif ext in ("pdf", "eps"):
            out = check_print(rel, raw, fact)
        elif ext == "dxf":
            out = check_dxf(raw, fact)
        elif ext == "png":
            out = check_png(rel, raw, fact)
        elif ext == "vectorcraft":
            if NAME.encode() not in gzip.decompress(raw):
                out.append("the title doesn't hold the name")
        else:
            text = raw.decode("utf-8")
            if "\r" in text:
                out.append("has Windows line endings")
            if GOLD.lower() in text.lower() and rel not in GOLD_OK:
                out.append("names the gold, and is not in GOLD_OK")
            if re.search("[\u0130\u0131]", text):
                out.append("holds a dotted capital I or a dotless i")
            if ext == "md":
                out += check_words(os.path.join(folder, *rel.split("/")), text)
        if any(PRIVATE.search(part) for part in unpacked(rel, raw)):
            out.append("holds a path of somebody's computer")
    except Exception as e:                         # a file that can't be read is a failure, never a skip
        out.append(f"can't be read: {type(e).__name__} {e}")
    return rel, out


def check_words(path, text):
    """Alt texts spell the name, and links lead to a file."""
    out = []
    for alt in re.findall(r"!\[([^\]]*)\]", text) + re.findall(r'<img[^>]*\balt="([^"]*)"', text):
        if NAME not in alt:
            out.append(f"alt text without the name: {alt!r}")
    if len(re.findall(r"<img\b", text)) != len(re.findall(r'<img[^>]*\balt="', text)):
        out.append("a picture without alt text")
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
            key = (rel, hashlib.sha256(f.read()).hexdigest(), tuple(sorted(colours)))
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
    ("a wrong name in a title", "svg/pactolus-full-white.svg", lambda b: b.replace(b"<title>Pactolus M", b"<title>Paktolus M"), "the title is"),
    ("live text", "templates/website-header.svg", lambda b: b.replace(b"</svg>", b'<text x="9" y="9">hi</text></svg>'), "contains ['text']"),
    ("a path of a computer", "pcb/README.md", lambda b: b + b"\nC:/" + b"Users/somebody\n", "path of somebody"),
)


def self_test(folder, pool):
    """Plant each fault in a copy, tell the manifest the new size, and see that the check finds it."""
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
                data["files"][rel]["bytes"] = len(new)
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
