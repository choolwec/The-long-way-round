# Added in versions 2 and 2.1
**Ways to play (city/ways.rs).** Twenty years; free building (endless money, nobody to please); six short games, always at Standard, each with bronze, silver and gold. A short game and the twenty years both end with a result window, after which the city can be carried on.
**Results (city).** Each piece of work is measured before and after against the trend in the rest of the city, in hours a month. Undone work does not count.
**People who write, programmes, medals.** Residents can be kept in touch with and write about their journeys. Ten city programmes. 26 medals, kept in the player's profile across cities.
**Launcher (app/launch.rs).** The same program without arguments: carry on, play, saved cities, settings, help, credits. Draws no city. Offers safe mode after a fault. Arguments: `--play`, `--launcher`, `--safe`, `--load <file>`.
**Tools (app/tools.rs, world/shape.rs).** Guide lines, one-click curves, bending, raising and lowering, sweeping, copying a road type from the map, saved designs.
**Finding things (app/ui).** Corner map, search (Ctrl+F), kept views, panel pages, filtered notices.
**Signals (world/signals.rs).** Suggested timings and a green wave along a street.
**Files (app/files.rs).** Saves are written to a second file and then swapped in. `<name>.txt` beside a save holds the text shown in lists and, on its second line, the seed and game time. A save never replaces a later one or another city; the old file is set aside as "(kept)". `running.lock` keeps the game to one copy at a time. `crash.txt` holds the last fault.
**Package (package/).** NSIS installer for one user, and a portable zip. Neither is signed. Nothing uses the internet.
