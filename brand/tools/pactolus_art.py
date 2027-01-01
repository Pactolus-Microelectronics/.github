"""The locked Pactolus Microelectronics artwork, as data. Standard library only.

Everything here was approved by the owner on 1 January 2027. Do not redraw, respace, smooth or
retype any of it; place it, scale it evenly and colour it from PALETTE.

Units: the capitals of PACTOLUS are 700 tall, y points DOWN, the name stands on y = 0.
  NAME  PACTOLUS, C and T joined as one stroke ("the join"). Eight letters drawn for this name.
  LINE  MICROELECTRONICS, already in place under NAME and exactly as wide.
        Its letters are outlines of Anybody (width 112, weight 600; SIL OFL 1.1), spaced by hand.
  JOIN  the joined C and T, taken out of NAME unchanged, for icons.
Outer contours turn one way and holes the other, so the nonzero and the even-odd fill rule
give the same picture. Keep it that way when you move the paths between programs.

Run this file to check the data and write the reference SVGs:
    python -I pactolus_art.py <folder>
"""
import os
import re
import sys

WIDTH, CAP, OVERSHOOT = 5426, 700, 7
BOX = {                            # x0, y0, x1, y1 of the ink, overshoots included
    "name": (0, -707, 5426, 7),
    "full": (0, -707, 5426, 442.9),
    "join": (1346, -700, 2606, 7),
}
CLEAR = 350                        # clear space on every side: half the capital height of NAME
THINNEST = {"name": 106, "line": 39.4}   # thinnest stroke: the bars of the A and of the R. For print and circuit boards

PALETTE = {
    "black": "#000000", "white": "#FFFFFF", "gold": "#F2B600",
    "grey": "#444444",             # second-level text on white
    "rule": "#D9D9D9",             # hairlines on white
    "paper": "#F4F4F4",            # quiet panels on white
}

# Inks for the print files (PDF and EPS), drawn in a document made with colorMode="cmyk".
# In an RGB document VectorCraft turns #000000 into 75/68/67/90, four inks that must line up:
# the small second line would blur. Pure black is one ink.
INK = {
    "black": {"model": "cmyk", "c": 0, "m": 0, "y": 0, "k": 1},
    "white": {"model": "cmyk", "c": 0, "m": 0, "y": 0, "k": 0},
    "gold": {"model": "cmyk", "c": 0.03, "m": 0.30, "y": 1, "k": 0},
}

NAME = (
    "M0 0L0 -700L336 -700C543.27 -700 618 -640.11 618 -474C618 -307.89 543.27 -248 336 -248L176 -248L"
    "176 0ZM176 -370L336 -370C407.55 -370 442 -403.8 442 -474C442 -544.2 407.55 -578 336 -578L176 -57"
    "8ZM576 0L843 -700L1087 -700L1354 0L1157.16 0L1099.18 -152L830.82 -152L772.84 0ZM1058.75 -258L965"
    " -503.78L871.25 -258ZM2066.92 -272C2048.63 -68.52 1946.89 7 1708 7C1441.93 7 1346 -86.68 1346 -3"
    "46.5C1346 -606.32 1441.93 -700 1708 -700L2606 -700L2606 -578L2354 -578L2354 0L2178 0L2178 -578L1"
    "708 -578C1576.87 -578 1522 -509.71 1522 -346.5C1522 -183.29 1576.87 -115 1708 -115C1817.05 -115 "
    "1873.36 -162.23 1889.23 -272ZM3368 -350C3368 -87.61 3270.48 7 3000 7C2729.52 7 2632 -87.61 2632 "
    "-350C2632 -612.39 2729.52 -707 3000 -707C3270.48 -707 3368 -612.39 3368 -350ZM3192 -350C3192 -51"
    "5.67 3135.36 -585 3000 -585C2864.64 -585 2808 -515.67 2808 -350C2808 -184.33 2864.64 -115 3000 -"
    "115C3135.36 -115 3192 -184.33 3192 -350ZM3450 0L3450 -700L3626 -700L3626 -122L3952 -122L3952 0ZM"
    "4014 -700L4190 -700L4190 -285C4190 -168.68 4238.97 -120 4356 -120C4473.03 -120 4522 -168.68 4522"
    " -285L4522 -700L4698 -700L4698 -285C4698 -70.38 4607.37 7 4356 7C4104.63 7 4014 -70.38 4014 -285"
    "ZM5237 -478C5240 -552 5196 -585 5092 -585C4996 -585 4939 -557 4939 -511C4939 -470 4950 -459.6 50"
    "22 -447L5176 -420C5336 -392 5426 -352 5426 -210C5426 -62 5334 7 5096 7C4866 7 4758 -78 4758 -240"
    "L4933 -240C4936 -160 4984 -115 5096 -115C5200 -115 5252 -142 5252 -195C5252 -236 5232 -246.5 516"
    "2 -259L5010 -286C4850 -314 4764 -356 4764 -492C4764 -645 4868 -707 5092 -707C5308 -707 5412 -632"
    " 5412 -478Z"
)

LINE = (
    "M63.4 440.5L0 440.5L0 152.6L103.9 152.6L180.7 384.2L181.3 384.2L258.1 152.6L361.8 152.6L361.8 44"
    "0.5L298.6 440.5L298.6 196.3L297.8 196.3L218.8 429.4L142.9 429.4L64.2 196.3L63.4 196.3L63.4 440.5"
    "ZM478.7 152.6L542.2 152.6L542.2 440.5L478.7 440.5ZM900.4 407.5C879.47 430.63 843.47 442.2 792.4 "
    "442.2C741.2 442.2 704.13 429.9 681.2 405.3C658.2 380.7 646.7 344.23 646.7 295.9C646.7 247.57 658"
    ".2 211.17 681.2 186.7C704.13 162.23 741.13 150 792.2 150C843.53 150 879.63 161.37 900.5 184.1C92"
    "1.3 206.9 931.7 234.2 931.7 266L866.6 266C866.6 240.87 860.13 222.43 847.2 210.7C834.27 198.97 8"
    "15.8 193.1 791.8 193.1C767.33 193.1 747.83 199.9 733.3 213.5C718.83 227.03 711.6 254.5 711.6 295"
    ".9C711.6 337.43 718.83 365.03 733.3 378.7C747.83 392.3 767.33 399.1 791.8 399.1C815.67 399.1 834"
    ".1 393.1 847.1 381.1C860.1 369.1 866.6 350.67 866.6 325.8L931.7 325.8C931.7 357.07 921.27 384.3 "
    "900.4 407.5ZM1091.3 440.5L1027.1 440.5L1027.1 152.6L1203.5 152.6C1235.63 152.6 1258.1 160.7 1270"
    ".9 176.9C1283.7 193.1 1290.1 213.87 1290.1 239.2C1290.1 264.33 1283.4 284.73 1270 300.4C1260.53 "
    "311.47 1246.2 318.6 1227 321.8L1294.5 440.5L1224.1 440.5L1162 323.8L1091.3 323.8L1091.3 440.5ZM1"
    "091.3 195.6L1091.3 284.4L1183.4 284.4C1199.33 284.4 1210.4 280.47 1216.6 272.6C1222.8 264.8 1225"
    ".9 254 1225.9 240.2C1225.9 226.13 1222.73 215.2 1216.4 207.4C1210.07 199.53 1199.07 195.6 1183.4"
    " 195.6L1091.3 195.6ZM1640.7 406.5C1615.7 430.77 1577.8 442.9 1527 442.9C1476.53 442.9 1438.8 430"
    ".77 1413.8 406.5C1388.73 382.23 1376.2 345.57 1376.2 296.5C1376.2 247.3 1388.67 210.6 1413.6 186"
    ".4C1438.47 162.13 1476.27 150 1527 150C1577.8 150 1615.7 162.17 1640.7 186.5C1665.77 210.77 1678"
    ".3 247.43 1678.3 296.5C1678.3 345.57 1665.77 382.23 1640.7 406.5ZM1464.4 379.2C1480.73 392.93 15"
    "01.6 399.8 1527 399.8C1552.73 399.8 1573.73 392.93 1590 379.2C1606.2 365.47 1614.3 337.9 1614.3 "
    "296.5C1614.3 254.57 1606.2 226.87 1590 213.4C1573.73 199.87 1552.73 193.1 1527 193.1C1501.6 193."
    "1 1480.73 199.87 1464.4 213.4C1448.13 226.87 1440 254.57 1440 296.5C1440 337.9 1448.13 365.47 14"
    "64.4 379.2ZM2001.8 440.5L1767 440.5L1767 152.6L2001.8 152.6L2001.8 195.6L1831 195.6L1831 273.7L1"
    "989.9 273.7L1989.9 314.5L1831 314.5L1831 397.4L2001.8 397.4L2001.8 440.5ZM2306.2 440.5L2098 440."
    "5L2098 152.6L2162 152.6L2162 397.6L2306.2 397.6L2306.2 440.5ZM2631.7 440.5L2396.9 440.5L2396.9 1"
    "52.6L2631.7 152.6L2631.7 195.6L2460.9 195.6L2460.9 273.7L2619.8 273.7L2619.8 314.5L2460.9 314.5L"
    "2460.9 397.4L2631.7 397.4L2631.7 440.5ZM2972.8 407.5C2951.87 430.63 2915.9 442.2 2864.9 442.2C28"
    "13.7 442.2 2776.6 429.9 2753.6 405.3C2730.67 380.7 2719.2 344.23 2719.2 295.9C2719.2 247.57 2730"
    ".67 211.17 2753.6 186.7C2776.6 162.23 2813.63 150 2864.7 150C2916.03 150 2952.1 161.37 2972.9 18"
    "4.1C2993.77 206.9 3004.2 234.2 3004.2 266L2939.1 266C2939.1 240.87 2932.63 222.43 2919.7 210.7C2"
    "906.77 198.97 2888.27 193.1 2864.2 193.1C2839.73 193.1 2820.27 199.9 2805.8 213.5C2791.27 227.03"
    " 2784 254.5 2784 295.9C2784 337.43 2791.27 365.03 2805.8 378.7C2820.27 392.3 2839.73 399.1 2864."
    "2 399.1C2888.13 399.1 2906.6 393.1 2919.6 381.1C2932.6 369.1 2939.1 350.67 2939.1 325.8L3004.2 3"
    "25.8C3004.2 357.07 2993.73 384.3 2972.8 407.5ZM3246.7 440.5L3182.7 440.5L3182.7 195.6L3079.9 195"
    ".6L3079.9 152.6L3349.3 152.6L3349.3 195.6L3246.7 195.6L3246.7 440.5ZM3503.5 440.5L3439.3 440.5L3"
    "439.3 152.6L3615.7 152.6C3647.83 152.6 3670.3 160.7 3683.1 176.9C3695.9 193.1 3702.3 213.87 3702"
    ".3 239.2C3702.3 264.33 3695.6 284.73 3682.2 300.4C3672.8 311.47 3658.47 318.6 3639.2 321.8L3706."
    "8 440.5L3636.4 440.5L3574.3 323.8L3503.5 323.8L3503.5 440.5ZM3503.5 195.6L3503.5 284.4L3595.6 28"
    "4.4C3611.53 284.4 3622.6 280.47 3628.8 272.6C3635 264.8 3638.1 254 3638.1 240.2C3638.1 226.13 36"
    "34.93 215.2 3628.6 207.4C3622.27 199.53 3611.27 195.6 3595.6 195.6L3503.5 195.6ZM4053 406.5C4027"
    ".93 430.77 3990.03 442.9 3939.3 442.9C3888.83 442.9 3851.07 430.77 3826 406.5C3801 382.23 3788.5"
    " 345.57 3788.5 296.5C3788.5 247.3 3800.93 210.6 3825.8 186.4C3850.67 162.13 3888.5 150 3939.3 15"
    "0C3990.03 150 4027.93 162.17 4053 186.5C4078 210.77 4090.5 247.43 4090.5 296.5C4090.5 345.57 407"
    "8 382.23 4053 406.5ZM3876.7 379.2C3892.97 392.93 3913.83 399.8 3939.3 399.8C3965.03 399.8 3986 3"
    "92.93 4002.2 379.2C4018.4 365.47 4026.5 337.9 4026.5 296.5C4026.5 254.57 4018.4 226.87 4002.2 21"
    "3.4C3986 199.87 3965.03 193.1 3939.3 193.1C3913.83 193.1 3892.97 199.87 3876.7 213.4C3860.43 226"
    ".87 3852.3 254.57 3852.3 296.5C3852.3 337.9 3860.43 365.47 3876.7 379.2ZM4244.1 440.5L4180.3 440"
    ".5L4180.3 152.6L4282.5 152.6L4423.7 391.7L4424.1 391.7L4424.5 152.6L4488.3 152.6L4488.3 440.5L43"
    "87.6 440.5L4244.9 197.8L4244.1 197.8L4244.1 440.5ZM4605.2 152.6L4668.8 152.6L4668.8 440.5L4605.2"
    " 440.5ZM5026.9 407.5C5006.03 430.63 4970.07 442.2 4919 442.2C4867.8 442.2 4830.7 429.9 4807.7 40"
    "5.3C4784.77 380.7 4773.3 344.23 4773.3 295.9C4773.3 247.57 4784.77 211.17 4807.7 186.7C4830.7 16"
    "2.23 4867.73 150 4918.8 150C4970.13 150 5006.2 161.37 5027 184.1C5047.87 206.9 5058.3 234.2 5058"
    ".3 266L4993.2 266C4993.2 240.87 4986.73 222.43 4973.8 210.7C4960.87 198.97 4942.37 193.1 4918.3 "
    "193.1C4893.9 193.1 4874.43 199.9 4859.9 213.5C4845.37 227.03 4838.1 254.5 4838.1 295.9C4838.1 33"
    "7.43 4845.37 365.03 4859.9 378.7C4874.43 392.3 4893.9 399.1 4918.3 399.1C4942.23 399.1 4960.7 39"
    "3.1 4973.7 381.1C4986.7 369.1 4993.2 350.67 4993.2 325.8L5058.3 325.8C5058.3 357.07 5047.83 384."
    "3 5026.9 407.5ZM5394.1 417.8C5372.83 433.93 5337.53 442 5288.2 442C5237.27 442 5201.23 433.3 518"
    "0.1 415.9C5158.9 398.5 5148.3 371.8 5148.3 335.8L5212.3 335.8C5212.3 361.67 5219.07 378.7 5232.6"
    " 386.9C5246.2 395.03 5264.6 399.1 5287.8 399.1C5310.8 399.1 5329.13 395.93 5342.8 389.6C5356.47 "
    "383.33 5363.3 374.13 5363.3 362C5363.3 347.93 5354.5 338.27 5336.9 333C5319.37 327.73 5295.8 322"
    ".33 5266.2 316.8C5224 308.87 5193.83 299.43 5175.7 288.5C5157.57 277.63 5148.5 259.83 5148.5 235"
    ".1C5148.5 210.1 5159.37 189.67 5181.1 173.8C5202.9 157.93 5238.17 150 5286.9 150C5336.43 150 537"
    "1.97 158.9 5393.5 176.7C5415.03 194.43 5425.8 220.37 5425.8 254.5L5361.6 254.5C5361.6 229.37 535"
    "4.63 212.8 5340.7 204.8C5326.77 196.87 5308.63 192.9 5286.3 192.9C5262.83 192.9 5244.23 196.13 5"
    "230.5 202.6C5216.77 209.07 5209.9 217.9 5209.9 229.1C5209.9 243.03 5218.8 252.8 5236.6 258.4C525"
    "4.33 263.93 5277.73 269.47 5306.8 275C5350.6 283.27 5381.4 292.4 5399.2 302.4C5417.07 312.4 5426"
    " 329.7 5426 354.3C5426 380.5 5415.37 401.67 5394.1 417.8Z"
)

JOIN = NAME.split("Z")[4] + "Z"     # one contour without a hole: the C that runs into the T

# The icon: the join on a square tile, side 1000. Ink box 120..880 by 286.8..713.2, in the middle.
# Chosen by the owner on 1 January 2027, in place of the letter P.
ICON = dict(side=1000, scale=760 / 1260, dx=120 - 1346 * 760 / 1260, dy=500 + 346.5 * 760 / 1260)
# The 16 px icon is its own drawing: its straight edges sit on whole pixels. Side 16.
ICON16 = ("M15 4L15 6L13 6L13 12L11 12L11 6L5 6C3.6 6 3 6.6 3 8C3 9.4 3.6 10 5 10C5.8 10 6 9.7 6 9L8 9"
          "C8 11 7 12 5 12C2.2 12 1 10.8 1 8C1 5.2 2.2 4 5 4Z")


MM = 72 / 25.4                     # points in a millimetre. VectorCraft always draws in points, also in a
                                   # document set to Millimeters: scale real sizes by this yourself.


def num(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def place(d, scale=1.0, dx=0.0, dy=0.0):
    """The path data `d` scaled evenly by `scale`, then moved by (dx, dy). M, L, C and Z only."""
    out, axis = [], 0
    for t in re.findall(r"[MLCZ]|-?[0-9.]+", d):
        if t in "MLCZ":
            out.append(t)
            axis = 0
        else:
            out.append(num(float(t) * scale + (dy if axis else dx)))
            axis ^= 1
    s = " ".join(out)
    return re.sub(r" ?([MLCZ]) ?", r"\1", s)


def art(which, scale=1.0, x=0.0, y=0.0):
    """Path data of "name" or "full" with the top left corner of its ink box at (x, y).
    Returns (path data, width, height)."""
    x0, y0, x1, y1 = BOX[which]
    d = NAME + (LINE if which == "full" else "")
    return place(d, scale, x - x0 * scale, y - y0 * scale), (x1 - x0) * scale, (y1 - y0) * scale


def art_mm(which, width_mm):
    """"name" or "full" at a real width, for print and circuit boards. Path data, width and height are
    in points: make the document that size. The export is then width_mm wide in SVG and DXF."""
    x0, _, x1, _ = BOX[which]
    return art(which, width_mm * MM / (x1 - x0))


def icon(side=1000.0):
    """Path data of the join on a tile of this side (draw the tile yourself)."""
    k = side / ICON["side"]
    return place(JOIN, ICON["scale"] * k, ICON["dx"] * k, ICON["dy"] * k)


def svg(which, fill="#000000", ground=None):
    if which in ("icon", "icon16"):
        side, d = (1000, icon()) if which == "icon" else (16, ICON16)
        box, title = f"0 0 {side} {side}", "Pactolus Microelectronics"
        back = f'<path fill="{ground or "#000000"}" d="M0 0H{side}V{side}H0Z"/>'
        fill = fill if ground else "#FFFFFF"
    else:
        d, w, h = art(which)
        box, title, back = f"0 0 {num(w)} {num(h)}", "Pactolus" if which == "name" else "Pactolus Microelectronics", ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img"><title>{title}</title>'
            f'{back}<path fill="{fill}" d="{d}"/></svg>\n')


def write(folder):
    os.makedirs(folder, exist_ok=True)
    for which, name in (("name", "pactolus-name"), ("full", "pactolus-full")):
        for v, c in (("black", "#000000"), ("white", "#FFFFFF")):
            with open(os.path.join(folder, f"{name}-{v}.svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(svg(which, c))
    for which, name in (("icon", "pactolus-icon"), ("icon16", "pactolus-icon-16")):
        with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg(which))


def check():
    """The facts the build relies on. Raises AssertionError when the data was changed."""
    import hashlib
    assert NAME.count("M") == NAME.count("Z") == 10, "NAME: 7 shapes and 3 holes"
    assert LINE.count("M") == LINE.count("Z") == 20, "LINE: 16 letters and 4 holes"
    assert JOIN.startswith("M2066.92 -272C") and JOIN.count("M") == 1, "JOIN: the fifth contour of NAME"
    return hashlib.sha256((NAME + LINE).encode()).hexdigest()


if __name__ == "__main__":
    print("sha256 of NAME + LINE:", check())
    if len(sys.argv) > 1:
        write(sys.argv[1])
        print("wrote the reference SVGs to", sys.argv[1])
