# Profile page: spdr 0.1.3

Date: 2026-12-30

## Problem / Motivation

The profile page named version 0.1.2 of `spdr`. Version 0.1.3 was published on crates.io on 30 December 2026, so the page was out of date.

## What Changed

| File | Change |
|---|---|
| `profile/README.md` | One version number in the row of `spdr`, from 0.1.2 to 0.1.3. |
| `docs/implementations/2026-12-30-profile-spdr-0.1.3.md` | New. This record. |

## Implementation Approach

Only the number changes. The rest of the row is still right, because 0.1.3 has the same code as 0.1.2.

## Design Decisions

- **The page keeps an exact version number.** So it needs a change like this one after each release of `spdr`.
- **The earlier record keeps 0.1.2.** It describes what was checked before 0.1.3 came out.

## Verification

1. crates.io lists 0.1.3 as the newest version of `spdr` and `spdr-cli`.
2. `git grep "0\.1\.2" profile/` finds nothing.

## Related Docs

- The page as a whole: [`2026-12-30-organisation-profile-ofp-keyway-studio.md`](2026-12-30-organisation-profile-ofp-keyway-studio.md)
- The release: [`spdr` v0.1.3](https://github.com/Pactolus-Microelectronics/spdr/releases/tag/v0.1.3)
