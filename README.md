# The Long Way Round

![The Long Way Round](docs/brand/a1.png)

A single-player roads and traffic game for Windows 11. You run the roads of a growing, invented region for twenty years: roads, junctions, lanes, signals, tolls and buses. The city grows and changes by itself, and every vehicle is somebody's journey.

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

The specifications are in `docs/specs`, decisions in `docs/DECISIONS.md` and the state of the work in `docs/PROGRESS.md`.

## Building

```
cargo run --release -p the-long-way-round
```

For Windows, from Linux (needs `mingw-w64`):

```
rustup target add x86_64-pc-windows-gnu
cargo build --release --target x86_64-pc-windows-gnu -p the-long-way-round
```

Then build the installer and the portable zip (needs `nsis`):

```
package/installer/build.sh target/x86_64-pc-windows-gnu/release/the-long-way-round.exe out
```

The logo, manual and soundtrack are made by `docs/brand/logo.py`, `docs/manual/make.js` and `docs/soundtrack/compose.py`.

## Checking

```
cargo test --release --workspace
cargo run --release -p lwr-city --example term -- 20 engineer 1 3   # plays 20 years: nothing|engineer, preset 0-2, seed
cargo run --release -p the-long-way-round --example play -- title shot:title   # drives the real interface by script
```

The typeface is Inter, under the SIL Open Font Licence (`crates/app/assets/fonts`).
