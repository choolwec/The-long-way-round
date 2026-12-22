# The Long Way Round

![The Long Way Round](docs/brand/a1.png)

A single-player roads and traffic game for Windows 11. You run the roads of a growing, invented region for twenty years: roads, junctions, lanes, signals, tolls and buses. The city grows and changes by itself, and every vehicle is somebody's journey.

![Everybody on the road is somebody](docs/manual/p2.jpg)

**Version 2.1.0** is complete. It has been tested on Linux and in a Windows emulator, but not yet on a real Windows laptop, so its speed there is still unknown. To carry on with the work, start with [HANDOVER.md](HANDOVER.md).

## What is in it

- 38 road types and 47 junction layouts, from a mini roundabout to a four-level stack, with control of every lane, signal and turn.
- Click any vehicle to see who is driving, where to, and why they are late.
- A city that grows, moves and makes rules without asking you: 24 briefs, 28 problem junctions, 37 events, 20 council rules and 12 storylines.
- The full twenty years, free building, or six short games with medals.
- A launcher, a tutorial, a [player's manual](package/Manual.pdf), an original soundtrack, and room for your own music.

Written in Rust, with its own simulation and renderer (wgpu). All places, people and money values are invented.

## Layout

| Crate | What it holds |
|---|---|
| `core` | Numbers, geometry, clocks, text |
| `world` | Land, road types, junction library, lane graph, edits, designs |
| `people` | Households, firms, journeys, names |
| `traffic` | Routes, driving, signals, buses |
| `city` | Growth, briefs, events, rules, incidents, money, inspectors, saves |
| `render` | Everything drawn in the world |
| `audio` | Effects, city sound, your music |
| `app` | Launcher, window, tools, interface |

## Documents

| Document | What it holds |
|---|---|
| [HANDOVER.md](HANDOVER.md) | What is left to do, step by step, on the laptop |
| [docs/DESIGN.md](docs/DESIGN.md) | The design as agreed before the build |
| [docs/specs](docs/specs) | How each layer works now |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions and their reasons |
| [docs/PROGRESS.md](docs/PROGRESS.md) | What is done and what is next |
| [docs/testing](docs/testing) | The ten testers' reports and five saved cities |
| [package/Manual.pdf](package/Manual.pdf) | The player's manual |

## Building

```
cargo run --release -p the-long-way-round
```

It is built with Rust 1.97. On Linux it also needs the ALSA development files (`libasound2-dev`) for sound. Building on Windows itself has not been tried yet; see step 2 of the handover.

For Windows, from Linux (needs `mingw-w64`):

```
rustup target add x86_64-pc-windows-gnu
cargo build --release --target x86_64-pc-windows-gnu -p the-long-way-round
```

Then build the installer and the portable zip (needs `nsis` and Python 3):

```
package/installer/build.sh target/x86_64-pc-windows-gnu/release/the-long-way-round.exe out
```

The finished logo, manual and soundtrack are in the repository. They were made by `docs/brand/logo.py` (needs the Barlow Condensed font files), `docs/manual/make.js` (needs Playwright) and `docs/soundtrack/compose.py` (needs NumPy and ffmpeg). The first and last expect Linux temporary folders.

## Checking

```
cargo test --release --workspace
cargo run --release -p the-long-way-round --example pace -- docs/testing/saves/twenty-years-busy.lwr 10000   # processor time
cargo run --release -p lwr-city --example term -- 20 engineer 1 3   # plays 20 years: nothing|engineer, preset 0-2, seed
cargo run --release -p the-long-way-round --example play -- title shot:title   # drives the real interface by script
```

The typeface is Inter, under the SIL Open Font Licence (`crates/app/assets/fonts`).

## Terms

Made for private use. See `package/Terms of use.txt` and `package/Third-party licences.txt`. All sums and traffic figures in the game are invented.
