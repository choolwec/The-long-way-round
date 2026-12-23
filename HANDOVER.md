# Handover: finish The Long Way Round on the laptop

Version 2.1.0, handed over on 22/12/2026. Everything needed is in this repository.

**In short.** The game is complete and packaged. It has never run on the laptop it was made for: it was built and tested on a Linux machine with no graphics card, and its Windows program was tried only in an emulator (Wine). What remains is to clone it to the laptop, measure it there, make it faster where the measurements say so, and fix what the owner notices in play.

## For the owner: how to start

1. On the laptop, open Claude Code. The [desktop app](https://code.claude.com/docs/en/desktop-quickstart.md) works, and so does the [terminal version](https://code.claude.com/docs/en/setup). It has to run **on the laptop itself**, not as a cloud session, or it cannot measure the laptop's speed. In the app, choose a local folder such as Documents.
2. Paste this:

> Clone the main branch of https://github.com/choolwec/The-long-way-round onto this laptop first. Then open HANDOVER.md in the cloned folder and follow it from step 1. Do all testing and optimisation here on this laptop, not in the cloud. Tell me when you need me to play or listen to something.

3. Claude will ask before it installs tools or changes things. Stay near for steps 4 and 7, which need your eyes, ears and hands.
4. Plug the laptop in and close other programs before anything is measured.

---

## For Claude: do these in order

### 1. Clone first

Do nothing else until the repository is on the laptop.

```powershell
git --version        # if missing: winget install --id Git.Git
cd $HOME\Documents
git clone --branch main https://github.com/choolwec/The-long-way-round
cd The-long-way-round
git log -1 --oneline
```

- If Documents is kept in OneDrive, clone to a folder outside it, such as `C:\Games`. Builds write several gigabytes to `target`.
- Check that you are on the laptop and not in a container: `Get-CimInstance Win32_Processor, Win32_VideoController | Select-Object Name` should show a Ryzen 5 4500U and Radeon graphics.
- Then read `CLAUDE.md`, this file to the end, `docs/PROGRESS.md` and `docs/DECISIONS.md`. Read `docs/DESIGN.md` and `docs/specs` when a part needs them.
- Work on a branch, `git switch -c laptop`, and commit often. Cloning needs no account, but pushing needs the owner to sign in to GitHub. Never ask for a password; let Git open its own sign-in window.

### 1b. Start the model agents, if the time for it is not over

Detailed models are made by agents in the cloud, paid for with credits that run out. The owner's prompt says when. **Do this before step 2**, following `docs/models/README.md`: it takes about 15 minutes to start them, and then they work alone while you go on with step 2. Collect their work every 20 to 30 minutes, and merge it after the first measurements of step 3, so that the cost of the new models can be seen.

If the time is over, or the owner does not want it, go to step 2. The game is complete without it.

### 2. Get it building on Windows

Building on Windows itself **has not been tried**. All Windows programs so far were cross-built on Linux with Rust 1.97.0 for `x86_64-pc-windows-gnu`. Expect small problems, and write the fix into the README.

Ask the owner before installing. The game needs Rust and Microsoft's C++ build tools (the [rustup guide](https://rust-lang.github.io/rustup/installation/windows-msvc.html) lists the parts and the licence terms):

```powershell
winget install --id Rustlang.Rustup
winget search --source winget --id Microsoft.VisualStudio     # find the present name of the Build Tools
```

In the build tools, choose "Desktop development with C++", including a Windows SDK. The SDK also provides `rc.exe`, which puts the icon in the program. Then:

```powershell
cargo build --release -p the-long-way-round --bins --examples
cargo test --release --workspace
```

On 4 cores of the build machine, building took about 6 minutes, building the tests 3 more, and running them under one. There are 83, and one more that is skipped on purpose. All must pass before you go on. If they fail only here, that is the first thing to fix.

### 3. Measure before changing anything

Write the numbers in a new file, `docs/PERFORMANCE.md`, with the date, power state, screen size and settings, so that every later change can be compared with them.

**Processor.** No window is needed:

```powershell
cargo run --release -p the-long-way-round --example pace -- docs/testing/saves/twenty-years-busy.lwr 5000
cargo run --release -p the-long-way-round --example pace -- docs/testing/saves/twenty-years-busy.lwr 10000
```

For comparison, on the build machine (4 cores of a 2.1 GHz Xeon, 22/12/2026):

| Vehicles on the road | City step, median / 95th / worst | Frame, processor only, median / 95th / worst |
|---|---|---|
| 4,854 | 2.3 / 8.4 / 14.7 ms | 1.1 / 1.7 / 7.6 ms |
| 9,701 | 3.0 / 9.3 / 14.2 ms | 1.2 / 1.6 / 7.6 ms |

**Graphics.** This has never been measured, and it is the main risk. The memory is a single channel shared by the processor and the graphics. The game shows only a smoothed "pictures a second" under Settings, Picture. So first add a repeatable measurement, for example a `--bench <save>` argument that flies a fixed path for a minute in the real window and prints median, 95th and worst frame times. Add graphics timing for each drawing pass if the card offers timestamp queries. Turn off "Match the screen's refresh rate" and "Lower the resolution when the game cannot keep up" while measuring, or they hide the truth.

Measure each of these, on mains power and again on battery:

| What | Why |
|---|---|
| `two-years.lwr`, high view and street level | Ordinary play |
| `twenty-years-busy.lwr`, high view and street level, at 1x and 4x | The worst ordinary case |
| Night, and rain | Lamps, windows and rain cost extra |
| Each of the three presets, and shadows off | To know what each setting buys |
| Vulkan against Direct3D 12 (`$env:WGPU_BACKEND='vulkan'` or `'dx12'`) | Vulkan is tried first only because it was the one tested |
| Memory use, and again after 30 minutes | Leaks, and slowing down when hot |

**Targets**, from the design: 30 frames a second at the worst, so 33.3 ms, with feel before looks. Aim for a steady 60 in ordinary play if the measurements allow it. Memory for the whole game: 6 to 8 GB at most.

### 4. Check what could not be checked before

Go through these with the owner. Nothing here has been tried on real Windows.

- [ ] The installer: build it (step 8) or use one the owner already has. Install, start from the Start menu, open a city, remove it. Windows is expected to warn that it is unsigned.
- [ ] The launcher, then Play. Full screen on and off, Alt+Tab, minimise, and the laptop's screen scaling (125 and 150 percent).
- [ ] Sound: effects, city sound and the soundtrack. No sound device was available before, so nobody has listened to the sound inside the game.
- [ ] The owner's own music folder: MP3, OGG, FLAC and WAV.
- [ ] Double-clicking a `.lwr` file opens that city.
- [ ] Sleep and wake, unplugging the power, and plugging in headphones during play.
- [ ] Closing the window saves the city. A second copy of the game says that it is already open.
- [ ] Safe mode from the Start menu.

Faults are written to `%APPDATA%\The Long Way Round\crash.txt`. Set `LWR_HOME` to another folder to test without touching the owner's own cities.

### 5. Optimise, one change at a time

Let the measurements choose the order. For each change: measure, change one thing, measure again, keep it only if it helps, and record both numbers. Places to look:

| If this is slow | Look at |
|---|---|
| Graphics, everywhere | `crates/render/src/renderer.rs` and `shaders`. Internal resolution, the half-resolution ambient occlusion, shadow map size (2048), number of full-screen passes. Shared memory makes full-screen passes dear |
| Graphics, high views | How far things are drawn (`Quality::reach`), `houses.rs`, `yards.rs`, `scene.rs`, detail levels |
| Hitches | Rebuilding pieces of the town after growth or building work; shaders compiled during play; saving |
| Processor, city step | `crates/traffic/src/flow.rs` (driving) and `route.rs` (finding ways). The 95th percentile matters more than the median |
| Processor, frame | `crates/app/src/app.rs` and `ui` |
| It wavers between sharp and soft | `Watch` in `crates/app/src/shell.rs`: seven steps down, lowering below 31 frames a second and rising above 45 |

If a target cannot be met, lower a default (preset, distance, "Most vehicles at once", now 10,000) and do not remove features. That is the owner's standing order of priorities: **feel first, smoothness second, looks third**.

Do not break these:

- **The simulation gives the same result from the same seed.** Tests check it. No clocks, and no hash-map order, in `core`, `world`, `people`, `traffic` or `city`.
- **Old cities must open.** Saves use postcard, which has no field names, so adding, removing or reordering a saved field breaks every existing city. Use `#[serde(skip)]`, or the JSON in `extra`. Check with `docs/testing/saves/version-1.lwr`.
- **Tuning values** are in `crates/core/src/tuning.rs`. They balance the game; do not change them to gain speed.

### 6. Test again

After optimising, and before packaging:

```powershell
cargo test --release --workspace
cargo run --release -p the-long-way-round --example play -- load:docs/testing/saves/two-years.lwr settle fuzz:11,4000 net
cargo run --release -p the-long-way-round --example play -- load:docs/testing/saves/last-month.lwr settle key:3 run:110 shot:end
```

- `play` drives the real interface by script, without a window. Its commands are listed at the top of `crates/app/examples/play.rs`. Pictures go to the `play` folder in the temporary folder. A healthy `net` line ends with `faults [], check Ok(())`.
- Open all five cities in `docs/testing/saves`.
- `cargo run --release -p lwr-city --example term -- 20 engineer 1 3` plays 20 years without pictures, to check the balance.
- `docs/testing` holds the ten testers' reports. They are a good list of things to try, but they describe builds **before** the fixes.

### 7. Let the owner play

Ask for at least an hour of play, then for: where it stuttered, what was confusing, where it got dull, and how driving and building feel. Fix what annoyed them. These answers matter more than anything in this file.

### 8. Package the next version

1. Raise the version in `Cargo.toml`, `package/installer/game.nsi`, `docs/manual/manual.html` and `package/How to start.txt`, and describe what is new in `crates/app/assets/news.json`.
2. If the manual changed: `node make.js` in `docs/manual`. It needs Node.js and Playwright.
3. Install NSIS (search for it with `winget search NSIS`) and run this in Git Bash, with `makensis` on the path:

```bash
package/installer/build.sh target/release/the-long-way-round.exe out
```

The script was only ever run on Linux. It needs Python 3 for the portable zip, and Git Bash may need help with its paths; if so, run `makensis` by hand from `package/installer` as the first line of `game.nsi` shows.

4. Install over the previous version, and check that the owner's cities are still there.
5. Tick the list in `docs/PROGRESS.md`, commit, and merge to `main` when the owner agrees. The programs themselves are not kept in the repository.

---

## Known and not fixed

None of these loses a city or stops the game.

| What | Note |
|---|---|
| The last years of a long game get dull | Money matters less and problems repeat. The largest thing left to improve in play |
| Undo is forgotten when a city is closed | Would need a new part in the save |
| Temporary measures and bus lines cannot be undone | Closing a line asks first |
| Names in Chinese or Japanese letters show as boxes | The bundled typeface, Inter, does not have them |
| A bus at its own stop says "Behind a stopped bus" | Wording only |
| Figures for a closed road lag behind | They are slow averages |
| The price shown and the price taken can differ by a few kwacha | Rounding of the last small mouse movement |
| Some through traffic leaves on the side it came from | Accepted, decision 44 |
| Buildings, traffic and crash figures are invented | Tuning values, not engineering data |

The testers' smaller remarks were not all checked again one by one after the fixes, so an unlisted small one may remain.

## How the owner likes to work

- Decide small things yourself, record them as one line in `docs/DECISIONS.md`, and keep going. Ask only when something cannot be undone or changes what the game is.
- Short messages in plain British English, leading with the result. Say plainly what was tested and what was not.
- Dates as DD/MM/YYYY, and money as ZMW 1,250,000.00.
- The repository is **public**. Keep names, email addresses, passwords and other personal details out of it. The game itself is for private use, and all places, people and money in it are invented.

## Where things are

| Path | What |
|---|---|
| `README.md` | What the game is, how to build and check it |
| `CLAUDE.md` | The rules Claude reads at the start of every session |
| `docs/DESIGN.md` | The design as agreed before the build, with a note on what changed |
| `docs/specs` | One page for each layer, up to date |
| `docs/DECISIONS.md` | Every decision and its reason |
| `docs/PROGRESS.md` | What is done, and the list to tick next |
| `docs/models`, `tools` | The standard for detailed models, the jobs, and the tools to make them |
| `docs/testing` | Ten testers' reports, and five saved cities |
| `docs/manual`, `package/Manual.pdf` | The player's manual and its source |
| `package` | Installer, soundtrack, licences and the texts that go with the game |
| `crates` | The game: about 30,000 lines of Rust in eight parts |
