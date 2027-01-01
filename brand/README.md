# The Pactolus Microelectronics brand

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="svg/pactolus-full-white.svg">
  <img src="svg/pactolus-full-black.svg" alt="Pactolus Microelectronics" width="360">
</picture>

*Open hardware, tested before it is trusted.*

One script [draws the brand files](tools/build_brand.py), and another [checks them](tools/check_brand.py). You may share these files unchanged, with credit: see [the licence](LICENSE-BRAND.md).

![Pactolus Microelectronics brand board: the logo in black and white, the icon, the colours, the typeface and the test states](guide/brand-board.png)

## Which file do I need?

| I want to | Take this |
|---|---|
| Put the logo on a web page or a slide | [`svg/pactolus-full-black.svg`](svg/pactolus-full-black.svg), or [white](svg/pactolus-full-white.svg) on black |
| Use it in a small or wide place | [`svg/pactolus-name-black.svg`](svg/pactolus-name-black.svg), or [white](svg/pactolus-name-white.svg) |
| Use it in a program that takes no SVG | [`png/`](png), 512 to 4096 px wide, with a clear background. Set the width after you place it: some programs show it very large at first |
| Print it | [`pdf/`](pdf) or [`eps/`](eps). Black is one ink |
| Put it on a circuit board | [`pcb/`](pcb), at real size, as SVG and DXF |
| Set an avatar, an app icon or a favicon | [`web/`](web) |
| Set the picture that a link to a repository shows | [`web/`](web), one `social-card` for each repository |
| Style a web page or a chart | [`tokens/`](tokens) and [`figures/`](figures) |
| Start a cover or a website header for one of our own projects | [`templates/`](templates) |
| Open the drawing itself | [`source/`](source), for VectorCraft |

## The logo

**PACTOLUS in heavy capitals, with C and T joined as one stroke.** Under it stands MICROELECTRONICS, exactly as wide as the name.

| Logo | What it is | Use it for |
|---|---|---|
| `full` | Both lines | The first choice: documents, banners, circuit boards, slides |
| `name` | PACTOLUS alone | Small or wide places: a website header, a footer, a title bar |
| `icon` | The joined C and T, white on a black square | Avatars, app icons, favicons |

**What the join says.** We read it as *claim* and *test*: C for claim, T for test, and one stroke, because we don't publish one without the other. It was first drawn as a trace that connects two points, and we found this meaning in it later.

**Why the icon is black and white.** A touchstone is a dark stone. People drew gold across it, and judged the gold by the streak it left. The icon is a dark tile with one stroke across it. The stroke stays white, because here gold has to be earned by passing a test.

![Pactolus Microelectronics logo: how the C runs into the bar of the T](guide/construction.png)

### Clear space

Keep half the height of the capitals free on every side. That is 6.45 % of the logo's width.

![Pactolus Microelectronics logo with its clear space](guide/clear-space.png)

### Smallest sizes

| | Screen | Print | Circuit board |
|---|---|---|---|
| `full` | 120 px wide | 30 mm wide | 20 mm wide |
| `name` | 60 px wide | 16 mm wide | 10 mm wide |
| `icon` | 16 px | | |

The icon has its own drawing for 16 px, [`web/favicon-16.png`](web/favicon-16.png). From 32 px, use the normal one.

![Pactolus Microelectronics logos at their smallest sizes](guide/smallest-sizes.png)

### Don't

- Don't colour it. There is a black one and a white one, and no gold, grey or outlined one.
- Don't type it, redraw it, stretch it, turn it, or move its two lines.
- Don't add a shadow, a glow or a frame.
- Don't put it on a picture or a pattern.

## Colours

| Name | Hex | Ink | Use |
|---|---|---|---|
| Black | `#000000` | 0 / 0 / 0 / 100 | The logo, text, black grounds |
| White | `#FFFFFF` | 0 / 0 / 0 / 0 | Paper, the logo on black |
| **Signal gold** | `#F2B600` | 3 / 30 / 100 / 0 | The signal, and nothing else |
| Grey | `#444444` | Screen only | Second-level text on white |
| Rule | `#D9D9D9` | Screen only | Hairlines and frames on white |
| Paper | `#F4F4F4` | Screen only | Quiet panels on white |

![Pactolus Microelectronics colours with their values and contrast](guide/colours.png)

### The gold rule

Gold says one of two things:

1. **This passed its test:** a small gold square before the words.
2. **This is the main action:** one gold button on a page, with black text. Every other button is black.

It follows from the name: gold from the river Pactolus was trusted only after the touchstone.

- No gold logo, heading, line, border or background.
- No gold text on white. Its contrast is 1.83 : 1, and text needs 4.5 : 1.
- Gold never stands alone. Words say the same thing beside it, for people who don't see the colour.
- Gold never marks something that was not tested. "Designed for" and "Not yet built" stay black.

![Pactolus Microelectronics gold rule, with right and wrong examples](guide/gold-rule.png)

### Test states

| State | Square |
|---|---|
| Test passed | Filled, gold |
| Not run | Empty, with a black outline |
| Test failed | Black, with a white cross |

They differ in shape as well as in colour, so they also work in black and white. The words always stand beside them.

## Type

**Archivo**, and no second typeface. It is free, under the SIL Open Font License 1.1. Get it from [Google Fonts](https://github.com/google/fonts/tree/main/ofl/archivo). The font file is not in this folder.

| Role | Weight | Tracking | Line height |
|---|---|---|---|
| Title | Bold 700 | −20 | 1.0 to 1.05 |
| Heading | SemiBold 600 | 0 | 1.2 to 1.3 |
| Text | Regular 400 | 0 | 1.45 |
| Label, menu, button | Medium 500 or SemiBold 600 | 0 | 1.3 |

- **Always choose the weight by name.** The file opens as SemiBold in some programs.
- **Use figures of equal width in tables** (the OpenType feature `tnum`).

![Pactolus Microelectronics type roles in Archivo](guide/type.png)

## Layout

- Black on white, or white on black. Square corners, and much empty space.
- All text starts at one left edge. Nothing is centred, except the icon on its tile.
- A large bold title, one plain sentence, then the facts in a table with thin black lines.
- No gradients, shadows, textures, stock photos or pictures from the myth.

## Words

- **The name** is "Pactolus Microelectronics" the first time, and then "Pactolus". Capitals belong to the logo.
- **Never turn the name into capitals by program.** With Turkish language rules, the letter i becomes a capital with a dot, and the name is then spelled wrong. Use the logo file.
- **The tagline** is "Open hardware, tested before it is trusted.", with its comma and its full stop.
- **No ™ or ® signs.** Nothing is registered.
- **The voice** is plain, short and exact. Say what was tested, and what was not.

## Charts

[`figures/pactolus.mplstyle`](figures/pactolus.mplstyle) is a style for matplotlib. Measured is a solid black line, simulated a dashed grey one, and a limit a thin black line with its name on it. Gold is only the marker of a passed test, with words beside it.

![Pactolus Microelectronics example chart with invented data: a measured and a simulated line stay under a limit](figures/demo.png)

## Build it and check it

Checking needs Python 3 and nothing else. It takes a few seconds:

```
python -I brand/tools/check_brand.py
```

To see that the check can fail, let it plant faults in a copy. It must find every one of them:

```
python -I brand/tools/check_brand.py --self-test
```

Building needs [VectorCraft](https://github.com/storytold/vectorcraft). This kit was made with version 0.25.1 on Windows 11. Install the typeface once, then build into a folder outside the repository with a short path:

```
python -I brand/tools/install_fonts.py <folder with the Archivo file>
python -I brand/tools/build_brand.py <empty folder>
```

Copy the result into `brand/`, run `build_brand.py brand --manifest` with the path of that folder, and check. The same scripts and the same VectorCraft give the same SVG files, byte for byte. The chart has [its own script](figures/build_demo.py), which needs matplotlib.

Sizes are constants at the top of `build_brand.py`. The outlines in `pactolus_art.py` are locked: the check knows their fingerprint.

## What we did not check

- **Trademarks.** A web search found two companies with Pactolus in their name: Pactolus Communications Software (telecom, now part of Radisys) and Pactolus Global Ltd (United Kingdom). Nobody has searched a trademark register, for the name or for the joined CT. Nothing here is registered.
- **Print.** The ink values of the gold come from VectorCraft's generic profile. Nothing was printed.
- **Circuit boards.** The sizes in `pcb/` are calculated. No board carries the logo yet.
- **The memory module** in `templates/module-drawing.svg` is a drawing. The DDR4 design has not been built. Never show the drawing as a photo of a product.

## Licence

The brand files are under [CC BY-ND 4.0](LICENSE-BRAND.md): share them unchanged, with credit. The scripts are under [Apache-2.0](tools/LICENSE-APACHE.txt), except `vcdriver.py`, which is under [MIT](tools/LICENSE-vcdriver.txt). MICROELECTRONICS is set in outlines of the typeface Anybody, and all other text in Archivo. Both are under the SIL Open Font License 1.1.
