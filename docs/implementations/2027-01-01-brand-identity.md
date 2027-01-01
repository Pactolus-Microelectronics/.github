# Brand identity: the logo, the kit and its checks

Date: 2027-01-01

Status: built and checked. The plan was written and committed before the build.

## Problem / Motivation

The organisation has no logo, no avatar and no social cards, and each repository looks different when somebody shares a link to it. The design of the identity is finished and approved by the owner. What is missing is a kit that anybody can use, and that can be rebuilt and checked instead of trusted.

## What Changed

| File | Change |
|---|---|
| `brand/` | New. The logo, cards, icons, templates, tokens and guide images, with the scripts that draw and check them. |
| `brand/README.md` | New. The brand guide. |
| `brand/tools/pactolus_art.py` | New. The locked outlines as data, with the sizes, colours and inks. |
| `brand/tools/build_brand.py` | New. Draws every file, and writes `manifest.json`. |
| `brand/tools/check_brand.py` | New. Checks the finished files, and plants faults to check itself. |
| `brand/tools/vcdriver.py` | New. The connection to VectorCraft, from the SuperconducTED kit (MIT). It now also looks in the folder where the Windows installer puts VectorCraft today. |
| `brand/tools/install_fonts.py` | New. Installs Archivo into VectorCraft. |
| `brand/figures/build_demo.py` | New. Draws the example chart with matplotlib. |
| `brand/LICENSE-BRAND.md` | New. CC BY-ND 4.0 for the brand files. The scripts are under Apache-2.0. |
| `profile/README.md` | The logo above the first heading. Nothing else on the page changes. |
| `docs/implementations/2027-01-01-brand-identity.md` | New. This record. |

## Implementation Approach

The pattern comes from two earlier kits of the same author (SuperconducTED and the Cassandra Collective): one script draws everything, one script checks everything, and a manifest lists every file.

1. **The artwork is data.** `brand/tools/pactolus_art.py` holds the approved outlines. Every script places, scales and colours them, and none of them changes them.
2. **`brand/tools/build_brand.py` draws every brand file** in VectorCraft's headless engine. Only the example chart has its own script, which uses matplotlib. Its contract:
   - inputs: the artwork module, the constants at the top of the script, and the typeface Archivo installed in VectorCraft;
   - output: one folder with the whole kit and `manifest.json`;
   - side effects: none outside that folder;
   - the same inputs and the same engine version give the same SVG files, byte for byte.
3. **Three kinds of document.** Screen files come from an RGB document. PDF and EPS files come from a CMYK document, so that black is one ink. Circuit-board files come from a document at the real size in millimetres.
4. **`brand/tools/check_brand.py` checks the result** with the standard library only. It reads the files themselves, and it has its own list of what must exist, so a mistake in the build can't excuse itself through the manifest.
5. **The checker is checked.** Faults are planted on purpose (a gold logo, a filled hole, a wrong size, a missing file), and each one must make it fail.

## Mathematical / Statistical Details

- **Ink area.** The area of a path is the sum of the signed areas of its contours (the shoelace formula, with each curve cut into 64 straight pieces). Outer contours turn one way and holes the other, so the sum is the ink, and a filled hole changes it. The area of an exported logo may differ from the approved one by 0.05 % at most.
- **Shape.** Area alone would miss a logo that was moved, mirrored or stretched. So each contour is also compared: its box may be off by 0.01 % of the logo's width, its own area by 0.3 % (coordinates are rounded to 0.001 points, which matters in the smallest holes), and it must turn the same way.
- **Ink in a PNG.** The sum of the opacity of all pixels is the area that the ink covers. It may differ from the artwork by 0.5 %, or by 3 % in pictures up to 64 px wide, where smoothing of the edges weighs more. That limit was first 2 %. The 32 px favicon came out 2.37 % lighter, its shape was right, and the limit was raised.
- **Picture against drawing.** In 24 rows of a PNG, every pixel that isn't beside an edge must have the colour that the outlines give at that point. At most 0.1 % may differ. This finds a picture that is mirrored, turned, shifted or of something else.
- **Real size.** VectorCraft draws in points, and 1 mm = 72 / 25.4 points. A logo that is *w* mm wide is scaled by *w* × (72 / 25.4) / 5426, because the name is 5,426 units wide.
- **Thinnest stroke.** At *w* mm the thinnest stroke is *w* × 39.4 / 5426 mm for the two-line logo and *w* × 106 / 5426 mm for the name alone. 39.4 is the bar of the R in MICROELECTRONICS and 106 the bar of the A in PACTOLUS, in the units of the artwork. Both were measured by casting a line from each edge to the opposite one. The design brief said 43 for the two-line logo, which was wrong: at 20 mm its thinnest stroke is 0.145 mm, not 0.158 mm.
- **Contrast.** WCAG 2 relative luminance and contrast ratio. Text needs 4.5 : 1 and graphics need 3 : 1.

## Design Decisions

- **Licence: CC BY-ND 4.0 for the brand files** (owner, 2027-01-01). People may share the logo unchanged. The alternative was CC BY 4.0, which also lets people change it.
- **Three test states** (owner, 2027-01-01): a filled gold square for passed, an empty square with a black outline for not run, and a black square with a white cross for failed. They differ in shape as well as in colour, and words always stand beside them.
- **Gold is a signal.** It marks a passed test or the one main action on a page. It is never used for the logo or for decoration.
- **The icon is the joined C and T** (owner, 2027-01-01). The first design was the letter P. It left out the join, which is the idea of the logo, and a white P on a square looks like a parking sign. The joined stroke is taken unchanged out of the locked name. Its cost: it says "CT", so it needs the name beside it. Keeping the P and using PACT were the alternatives. PACT was too small below 64 px.
- **The 16 px icon is its own drawing** (owner, 2027-01-01). Scaled down, the strokes fell between pixels and turned into a grey blur.
- **The meaning is stated as a reading.** The guide says that we read C and T as claim and test, and that the join was first drawn as a trace. It doesn't claim that this was the intention.
- **No gold square on the organisation card** (owner, 2027-01-01). The tagline is a promise, not a test result.
- **The button of the website header is gold** (owner, 2027-01-01). The approved picture showed it in black, but it is the one main action on the page.
- **The cover says "8 GB or 16 GB"** (owner, 2027-01-01), for version 2 of the design. The organisation page describes the design as it is today, with 8 GB. The cover also says "draft" and "Not yet built".
- **The smallest circuit-board size stays 20 mm** for now, as in the design brief, although its thinnest stroke is thinner than the brief said. `brand/pcb/README.md` gives the right numbers and says when to take the next size.
- **The manifest holds a fingerprint (SHA-256) of every file.** So a file that was changed by hand after the build is found, also where no other check looks.
- **Two exemptions from the contrast rule.** Gold on white is 1.83 : 1 and the hairline grey is 1.41 : 1, below the 3 : 1 that graphics need. Both are part of the approved design. Black words always stand beside or on the gold, and nothing is lost without the hairlines. The check prints both exemptions every time, so that they aren't hidden.
- **The chart cuts its own Regular weight.** matplotlib takes the SemiBold out of the variable Archivo file, which is too heavy. The script makes the Regular with fontTools, which matplotlib brings with it.
- **`brand/.gitattributes`.** Without it, Git on Windows may change the line endings of SVG and text files, and the sizes in the manifest would no longer fit.

## Verification

Run on 1 January 2027 with VectorCraft 0.25.1 on Windows 11 (build 26300) and Python 3.12. The chart was made with matplotlib 3.11.2.

1. **The engine draws the locked artwork correctly.** A proof script, run before anything was built, drew the logos, exported them and read them back: 53 checks, 0 problems.
2. **The kit passes its check:** `python -I brand/tools/check_brand.py` reads 135 files (7.5 MB) and reports "All checks passed."
3. **The check can fail:** `python -I brand/tools/check_brand.py --self-test` found 32 of 32 planted faults. Among them are a gold logo (in SVG, PNG, PDF and EPS), a filled hole, a wrong size and a missing file.
4. **Building again gives the same drawings.** In builds made at different times, all SVG and DXF files and the tokens were the same, byte for byte. PNG, PDF, EPS and source files differ, because VectorCraft writes the time into them. Their pixels and drawings were the same.
5. **The templates match the approved pictures.** The cover was measured: every line of text within 2 px, on a page 765 px wide. The website header and the module drawing were laid over the approved picture and compared by eye.
6. **A separate check, with its own code,** compared the logo with the approved outlines and pictures: they are the same. It also planted 27 faults of its own, and the first version of the check missed 26 of them. It found the wrong thinnest stroke too. The check was then made stricter: it now compares pictures with their drawings, looks at the logos inside the templates, and compares titles, colours and the licence. All 27 faults were then planted again, and all were found. What the check still can't see, such as missing words in a template, is listed at the top of `check_brand.py`.
7. **The logo on the organisation page** uses the same code as the page of the Cassandra Collective, where it shows correctly.
8. **The font installer** ran without a problem. Archivo was already installed, so the copying itself was not tested with this script.

Not checked:

- Nothing was printed, and no colour proof was made.
- The check can't read the words inside a picture, and it can't judge whether a sentence in the guide is true. Both were read by eye.
- No circuit-board program has read the SVG or DXF files, and no board carries the logo.
- No trademark register was searched, for the name or for the joined CT.
- The files were not opened in Illustrator, Inkscape or other drawing programs.

## Related Docs

- The organisation page: [`2026-11-16-organisation-profile.md`](2026-11-16-organisation-profile.md)
- The earlier kits: [SuperconducTED](https://github.com/SuperconducTED/.github/tree/main/brand) and the [Cassandra Collective](https://github.com/Cassandra-Collective/.github/tree/main/brand)
