# Brand identity: the logo, the kit and its checks

Date: 2027-01-01

Status: plan, written before the build. The verification section is filled in when the checks have run.

## Problem / Motivation

The organisation has no logo, no avatar and no social cards, and each repository looks different when somebody shares a link to it. The design of the identity is finished and approved by the owner. What is missing is a kit that anybody can use, and that can be rebuilt and checked instead of trusted.

## What Changed

| File | Change |
|---|---|
| `brand/` | New. The logo, cards, icons, templates, tokens and guide images, with the scripts that draw and check them. |
| `brand/README.md` | New. The brand guide. |
| `brand/LICENSE-BRAND.md` | New. CC BY-ND 4.0 for the brand files. The scripts are under Apache-2.0. |
| `profile/README.md` | The logo above the first heading. Nothing else on the page changes. |
| `docs/implementations/2027-01-01-brand-identity.md` | New. This record. |

## Implementation Approach

The pattern comes from two earlier kits of the same author (SuperconducTED and the Cassandra Collective): one script draws everything, one script checks everything, and a manifest lists every file.

1. **The artwork is data.** `brand/tools/pactolus_art.py` holds the approved outlines. Every script places, scales and colours them, and none of them changes them.
2. **`brand/tools/build_brand.py` draws every file** in VectorCraft's headless engine. Its contract:
   - inputs: the artwork module, the constants at the top of the script, and the typeface Archivo installed in VectorCraft;
   - output: one folder with the whole kit and `manifest.json`;
   - side effects: none outside that folder;
   - the same inputs and the same engine version give the same SVG files, byte for byte.
3. **Three kinds of document.** Screen files come from an RGB document. PDF and EPS files come from a CMYK document, so that black is one ink. Circuit-board files come from a document at the real size in millimetres.
4. **`brand/tools/check_brand.py` checks the result** with the standard library only. It reads the files themselves, and it has its own list of what must exist, so a mistake in the build can't excuse itself through the manifest.
5. **The checker is checked.** Faults are planted on purpose (a gold logo, a filled hole, a wrong size, a missing file), and each one must make it fail.

## Mathematical / Statistical Details

- **Ink area.** The area of a path is the sum of the signed areas of its contours (the shoelace formula, with each curve cut into 64 straight pieces). Outer contours turn one way and holes the other, so the sum is the ink, and a filled hole changes it. The area of an exported logo may differ from the approved one by 0.05 % at most.
- **Real size.** VectorCraft draws in points, and 1 mm = 72 / 25.4 points. A logo that is *w* mm wide is scaled by *w* × (72 / 25.4) / 5426, because the name is 5,426 units wide.
- **Thinnest stroke.** At *w* mm the thinnest stroke is *w* × 43 / 5426 mm for the two-line logo and *w* × 106 / 5426 mm for the name alone. 43 and 106 are the thinnest strokes of the artwork, in its own units.
- **Contrast.** WCAG 2 relative luminance and contrast ratio. Text needs 4.5 : 1 and graphics need 3 : 1.

## Design Decisions

- **Licence: CC BY-ND 4.0 for the brand files** (owner, 2027-01-01). People may share the logo unchanged. The alternative was CC BY 4.0, which also lets people change it.
- **Three test states** (owner, 2027-01-01): a filled gold square for passed, an empty square with a black outline for not run, and a black square with a white cross for failed. They differ in shape as well as in colour, and words always stand beside them.
- **Gold is a signal.** It marks a passed test or the one main action on a page. It is never used for the logo or for decoration.
- **`brand/.gitattributes`.** Without it, Git on Windows may change the line endings of SVG and text files, and the sizes in the manifest would no longer fit.

## Verification

Not run yet.

## Related Docs

- The organisation page: [`2026-11-16-organisation-profile.md`](2026-11-16-organisation-profile.md)
- The earlier kits: [SuperconducTED](https://github.com/SuperconducTED/.github/tree/main/brand) and the [Cassandra Collective](https://github.com/Cassandra-Collective/.github/tree/main/brand)
