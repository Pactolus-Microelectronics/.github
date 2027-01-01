<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../brand/svg/pactolus-full-white.svg">
  <img src="../brand/svg/pactolus-full-black.svg" alt="Pactolus Microelectronics" width="360">
</picture>

# Pactolus Microelectronics

*Open hardware, tested before it is trusted.*

In the myth, King Midas washed his golden touch into the river Pactolus, and from then on the gold lay in sand that anyone could pan. The Lydians who gathered it trusted none of it until it had been tested on a touchstone. Chips are made of sand. We design memory, tools and chips in the open, and we publish what is needed to test every claim we make.

This is the continuation of the [Open Memory Initiative](https://github.com/The-Open-Memory-Initiative-OMI), whose organisation remains as the archive of the work up to 2026. It is the work of a single maintainer, [Mert Efe Şensoy](https://github.com/mertefesensoy), not a consortium.

## New: three projects for DDR5 memory, version 0.1.0

*30 December 2026.* A memory stick carries a small ID card, called SPD. It also holds the fast settings: Intel's format is XMP, and AMD's is EXPO. We made one open text file for both.

- **Try it in your browser:** [the Open Fast Profile playground](https://pactolus-microelectronics.github.io/open-fast-profile/). Nothing to install, and your files stay on your computer.
- **See how it works:** [the presentation](https://github.com/Pactolus-Microelectronics/open-fast-profile/blob/main/presentation/Keyway-presentation.pdf), 32 slides.
- **Use it on Windows:** [OFP Studio](https://github.com/Pactolus-Microelectronics/ofp-studio/releases/tag/v0.1.0). It has a practice stick, so you need no hardware.

All three are early versions, open for comments. Nobody has started a computer with a card that was made this way, so don't write one to a memory stick.

## Programs

| Program | In the story | What it is | Where it stands today |
|---|---|---|---|
| **Memory** · [`ddr4-udimm`](https://github.com/Pactolus-Microelectronics/ddr4-udimm) | The Treasury | A reference design for an 8 GB DDR4 UDIMM, built from public sources only, with the reasoning written down. | **Schematic only.** It passes the electrical rule check with [0 violations](https://github.com/Pactolus-Microelectronics/ddr4-udimm/blob/main/exports/erc.json) and has a generated netlist, parts list and PDF. Decoupling, termination and the SPD device are open items. There is no board layout and no board. |
| **Tooling** · [`spdr`](https://github.com/Pactolus-Microelectronics/spdr) | The Touchstone | A read-only decoder and linter for DDR5 SPD data, written in Rust. It checks a module's timing and structure, not just its checksum. | **Released:** version 0.1.3 on [crates.io](https://crates.io/crates/spdr). It covers unbuffered modules and has been [confirmed against one real module](https://github.com/Pactolus-Microelectronics/spdr/blob/main/docs/validated-against.md) so far. The Keyway firmware uses it to decode cards. |
| **Standard** · [`open-fast-profile`](https://github.com/Pactolus-Microelectronics/open-fast-profile) | The Coin | Open Fast Profile (OFP): one small text file for the fast settings of DDR5 memory. Tools turn it into the bytes of XMP 3.0 and EXPO, and back. | **Draft 0.1, for comments.** Three tools, in Python, Rust and C, pass the same [351 test cases](https://github.com/Pactolus-Microelectronics/open-fast-profile/tree/main/suite). What we [tested, and what we didn't](https://github.com/Pactolus-Microelectronics/open-fast-profile#what-we-tested-and-what-we-didnt). |
| **Firmware** · [`keyway`](https://github.com/Pactolus-Microelectronics/keyway) | The Goldsmith | Firmware for an STM32F407 board. It finds damaged blocks in the fast settings of a card, and repairs one format from the other. | **Version 0.1.0, tested on one board.** In the test of 29 December 2026 it repaired [500 of 500 damaged blocks](https://github.com/Pactolus-Microelectronics/keyway#tested-and-not-tested). An F-RAM plays the card: no real memory stick is connected. |
| **App** · [`ofp-studio`](https://github.com/Pactolus-Microelectronics/ofp-studio) | The Mint | A desktop app that shows XMP, EXPO and OFP side by side, makes new profiles, and puts them on the Keyway board or into a file. | **Version 0.1.0, for Windows 11.** The same code played the whole show [six times with the real board](https://github.com/Pactolus-Microelectronics/ofp-studio#tested-and-not-tested). The program to download was tested only with the practice stick. |
| **Silicon** | The River | Chips designed in the open and fabricated on shared runs that anyone can buy into. | **Not started.** The first planned contribution is a dense memory test array, with its retention time measured. No design exists yet. |

## How we work

- **The open alternative comes first.** When something is behind an NDA or priced out of reach, we map the wall and build what can be built in the open.
- **Pass criteria are written down before the work is run.**
- **Every number we publish has a recorded source.**
- **Aims are stated as aims.** Until something is built and measured, we say what we are building, not what it achieves.
- **Results that did not work are published with the same care as those that did.**
- **No NDA, leaked or proprietary material, ever.**

## Contributing

Open an issue or a pull request on the relevant repository. The most useful help right now:

- **Design review of the DDR4 schematic.** Errors and gaps in the schematic, the 288-pin pin map and the documents.
- **Comments on the [OFP specification](https://github.com/Pactolus-Microelectronics/open-fast-profile/blob/main/SPEC.md).** Tell us what is wrong or unclear while it is still a draft.
- **SPD dumps from DDR5 modules that you own,** so `spdr` and OFP can be checked against more of them. Read [how to send one](https://github.com/Pactolus-Microelectronics/open-fast-profile#help) first.

An honest "I can do this part but not that one" is worth more than a general offer.

## Licences

The hardware design in `ddr4-udimm` is under CERN-OHL-S-2.0, and its documents are under CC-BY-SA-4.0. Code is under Apache-2.0, as stated in each repository. Open Fast Profile is more open, so that everybody can build it into their own products: its specification is under CC BY 4.0, and most of its test cases are under CC0.

XMP is a trademark of Intel Corporation. EXPO and AMD are trademarks of Advanced Micro Devices, Inc. These projects aren't connected to, or approved by, Intel, AMD or JEDEC.

> If it can't be inspected, it can't be trusted.
