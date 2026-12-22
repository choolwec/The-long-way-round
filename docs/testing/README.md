# The ten testers of version 2.1

On 22/12/2026 ten testers each spent 31 to 50 minutes trying to break the game, in two groups of five. Their reports are here as they were written, so **they describe the builds before the fixes**.

| Group | Testers | Tested | Fixed in |
|---|---|---|---|
| First | 2, 3, 4, 7, 9 | Version 2.1 before its first fixes. About 85 findings, 9 of them crashes | `614f37c`, `9068206` |
| Second | 1, 5, 6, 8, 10 | The build with those fixes. About 60 findings, no crashes | `e7669be` |

All the crashes, the ways to lose a city and the other serious faults were fixed. Many of the testers' steps were then repeated on the fixed build, but not every finding was checked one by one. What is known to remain is listed in [HANDOVER.md](../../HANDOVER.md). Before treating a line in a report as a fault, repeat it on the present build.

## Reading the reports

- Words such as `load:… settle key:X at:-85,2300` are commands for the scripted player, `cargo run --release -p the-long-way-round --example play -- …`. The list of commands is at the top of `crates/app/examples/play.rs`.
- Paths under `/tmp`, scripts such as `b2.py` and pictures such as `t5_oa1` were on the build machine and are not kept.
- Line numbers in the code have moved since.

## Saved cities for testing (`saves`)

| File | What it is | Use it for |
|---|---|---|
| `two-years.lwr` | Two years in, about 1,400 vehicles. The testers' `two.lwr` | Ordinary play |
| `twenty-years-busy.lwr` | Year 20, about 3,400 vehicles, 1,878 roads. Their `long.lwr` | Speed |
| `last-month.lwr` | December of the last year. Their `e20.lwr` | The end of the twenty years, about a minute away at 4x |
| `short-game-ending.lwr` | The short game Gridlock at its end | The result window |
| `version-1.lwr` | Saved by version 1. Their `day.lwr` | Old saves must still open |

Copy a file before you play it from the Saves folder, so that the original stays as it is.
