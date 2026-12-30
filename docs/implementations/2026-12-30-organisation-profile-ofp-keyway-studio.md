# Organisation profile: Open Fast Profile, Keyway and OFP Studio

Date: 2026-12-30

## Problem / Motivation

Version 0.1.0 of `open-fast-profile`, `keyway` and `ofp-studio` was released on 2026-12-30. The profile page still listed only `ddr4-udimm`, `spdr` and the planned Silicon program, so a visitor could not find the three new projects from the organisation's front page.

The licence sentence was also no longer true for every repository: the OFP specification is under CC BY 4.0, and most of its test cases are under CC0.

## What Changed

| File | Change |
|---|---|
| `profile/README.md` | A section for the release of 30 December, three new rows in the programs table, one sentence in the `spdr` row, two points under Contributing, the licences, and the trademark notice. |
| `docs/implementations/2026-12-30-organisation-profile-ofp-keyway-studio.md` | New. This record. |

## Implementation Approach

The page keeps its structure and its rule: every status claim links to what backs it.

- The 351 test cases link to `suite/` in `open-fast-profile`.
- The 500 repaired blocks link to the section "Tested, and not tested" in `keyway`.
- The six rounds with the real board link to the same section in `ofp-studio`.

## Mathematical / Statistical Details

Does not apply. No number was calculated for this page. Each one comes from the README, a file or the release of its repository, or from crates.io.

## Design Decisions

- **The limits stand next to the news.** The page says that nobody has started a computer with a card made this way, that no real memory stick is connected to Keyway, and that the program to download was tested only with the practice stick.
- **The new rows continue the story of the page.** The Coin: Lydian coins carried a stamp, and an OFP profile says who made it. The Goldsmith mends what is damaged. The Mint is where new ones are made.
- **"Firmware", not "Hardware", for Keyway.** It runs on a board that anyone can buy. It is not a board of our own design.
- **The licence sentence names the repository.** It said that documents are under CC-BY-SA-4.0 "as stated in each repository". Only `ddr4-udimm` states that. The code of `spdr`, `keyway` and `ofp-studio` is under Apache-2.0. The READMEs of `keyway` and `ofp-studio` name the parts from others: a public card under MIT, and in `ofp-studio` two typefaces under the SIL Open Font License.
- **The other rows stay as they were,** because nothing in them changed.

## Verification

Done on 2026-12-30, before the merge:

1. Open https://github.com/Pactolus-Microelectronics without signing in, and confirm that the page renders and the table has six rows. **Before the merge, only on the branch:** GitHub renders `profile/README.md` with one table of six rows. The page of the organisation shows only what is on `main`, so it is opened after the merge, and that result is not in this record.
2. Follow each link on the page, with its anchor, and confirm that it resolves. **Good:** a script opened all 22 addresses of the page and of this record without signing in. Each answered 200, and each of the four anchors is a heading on its page.
3. Compare each number and each status with the README of its repository. **One sentence was wrong and is corrected:** the licences, see Design Decisions. The rest fits:
   - `ddr4-udimm`: 0 violations in `exports/erc.json` on 5 sheets. Decoupling, termination and the SPD device are open, and there is no layout and no board.
   - `spdr`: version 0.1.2 on crates.io, and one module in `docs/validated-against.md`. `ffi/src/lib.rs` of `keyway` calls it to decode a card.
   - `open-fast-profile`: 351 cases, passed by the tools in Python, Rust and C. The presentation has 32 pages.
   - `keyway`: 500 healed blocks of 500 on 29 December 2026, on one board.
   - `ofp-studio`: six times with the real board, on 29 and 30 December 2026. The release text says that the program to download played the show only with the practice stick.

## Related Docs

- The first version of the page: [`2026-11-16-organisation-profile.md`](2026-11-16-organisation-profile.md)
- The releases: [`open-fast-profile`](https://github.com/Pactolus-Microelectronics/open-fast-profile/releases/tag/v0.1.0), [`keyway`](https://github.com/Pactolus-Microelectronics/keyway/releases/tag/v0.1.0), [`ofp-studio`](https://github.com/Pactolus-Microelectronics/ofp-studio/releases/tag/v0.1.0)
