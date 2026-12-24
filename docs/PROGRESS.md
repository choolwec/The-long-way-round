# Progress
Version 2.2.0, with detailed models, is built and measured on the laptop. What is left: the owner's own checks and an hour of play (`HANDOVER.md`, steps 4 and 7).

- [x] Toolchain: Linux dev, Windows cross-build, software rendering
- [x] Specs (docs/specs)
- [x] core
- [x] world (38 road types, 47 templates, map, edits, blueprints)
- [x] people
- [x] traffic
- [x] city (24 briefs, 15 requests, 28 problem junctions, 37 events, 20 rules, 12 storylines, growth, incidents, money, inspectors, two test bots)
- [x] render
- [x] audio
- [x] app
- [x] integration and tuning (20-year games)
- [x] Windows package (`package/` holds the texts that go with the program)
- [x] version 2: fuller city, people, results, programmes, medals, free building, short games
- [x] version 2: logo, launcher, opening, credits, soundtrack, manual, installer
- [x] three rounds of testing: everything works; long games and balance; is it fun
- [ ] speed, feel and music checked on the target laptop
Balance runs: `cargo run --release -p lwr-city --example term -- <years> <nothing|engineer> <preset 0-2> <seed>`.
Graphics speed has only been estimated, because all pictures so far were drawn in software.

## Version 2.1: interface and mechanics, then ten testers
Asked for: the best interface and mechanics possible; then ten testers (good and bad users, people trying to break it), at least 30 minutes each, touching everything; then fix what they find.
- [x] tools: guide lines and alignment; smooth (one-click) curves; bend a road by its middle; raise and lower existing junctions; sweep to demolish or change type; pick a road type from the map; right-click steps back one point; designs and interchanges join roads at their ends; bus line take-back and route preview
- [x] interface: map in the corner; find (Ctrl+F); saved views; name of what is under the pointer; tabs in the inspector; signal diagram and timeline; notices with filters; notes that do not cover the view; recent road types; small screens
- [x] traffic: green wave along a street; check lane use, blocked junctions and stuck vehicles
- [x] ten testers, fixes, second check
- [x] installer, launcher, old saves, package 2.1.0
- [x] documents brought up to date, design and test reports added, merged to `main`

## Next: on the laptop
Tick these as they are done. The steps are in `HANDOVER.md`.
- [x] builds and passes its tests on Windows itself (23/12/2026)
- [x] detailed models: agents started, work collected and merged (`docs/models/README.md`) (23/12/2026)
- [x] speed measured on mains power, before any change (23/12/2026); on battery still to do
- [ ] sound, music folder, installer and full screen checked
- [ ] speed improved until it meets the targets, or the defaults lowered: 58 to 81 frames a second in every view; one frame of 64 to 85 ms is left when the town adds streets
- [ ] played by the owner, and what annoyed them fixed
- [x] next version packaged: 2.2.0 (23/12/2026)

## Version 2.3: a last round of looks and faults before the owner plays
Asked for on 23/12/2026: an in-depth round of testing, fixes and improvements, and an honest answer to "does it look as good as it can be?". The owner then asked for the rest to be done in the cloud.
- [x] pictures of twelve views, and a list of what looked weak
- [x] towers, flats, plots, fields, far trees, church, paving and open land improved and merged; all nine model agents have finished
- [x] stars no longer shine through rain clouds (built, but not yet checked in a picture)
- [x] new player's first minutes and menus; 24,000 random actions over five cities without a fault (before the last merges)
- [x] 83 tests pass after the last merge, and no model is marked WRONG
- [x] ground: was too dry and beige. Bring back some green in lawns, parks and open land, keep the clean paving, and soften the dark blotches that look like mould (`shaders/scene.wgsl`, `ground.rs`). The roundabout in the centre should be a green one
- [x] some dark green vegetable beds beside markets look like stray blocks: they were tall maize, now only in plots and fields
- [x] river no longer purple at dusk and dawn; stars keep out of the red evening sky, and a picture shows none through rain cloud
- [x] Settings wording about 10,000 vehicles (`crates/app/src/ui/windows.rs`)
- [x] random actions again on the merged version: 3,000 in each of four cities, and in the busiest 3 runs of 800, no faults; 83 tests pass
- [x] speed of the merged version, both cities: 54 to 79 frames a second, about 4 lower than 2.2.0. The default stays at 720 lines
- [x] win back speed in the main drawing pass: measured on the laptop at f475679, 60 to 64 frames a second in the busy city (see `PERFORMANCE.md`)
- [x] version number 2.3.0, news, manual cover and `package/How to start.txt`
- [x] installer (44 MB) and portable zip (58 MB), built on the laptop from f475679; 84 tests pass on Windows; silent install, run and removal worked, but see the next line
- [x] the first removal stopped with code 2, and a second one minutes later succeeded: Windows holds the program file for a moment after the game closes. See 2.3.1
- [x] a quiet run of `--bench` on the two-year city: 56 to 63 frames a second (see `PERFORMANCE.md`)
- [ ] merge to `main`, when the owner agrees
- [x] the honest answer, with pictures from `docs/testing/pictures`

## Version 2.3.1: a full check before the owner plays
Asked for on 23/12/2026: "completely done" before the first game, with a full check.
- [x] cars no longer stand on the grass after a busy junction is rebuilt; test `rebuilding_a_jam_leaves_nobody_on_the_grass`
- [x] undo and redo no longer send cars down another road, since a road that is gone may leave its number to a new one
- [x] every layout that fits, and changing, turning, removing, bending and moving roads, at the worst junctions of two cities with their queues, each with undo, redo and undo: 380 pieces of work, nobody misplaced (`cargo run --release -p lwr-city --example rebuild -- docs/testing/saves/twenty-years-busy.lwr 7 3`)
- [x] a new player's first minutes: new city, all eight lessons, first road, junction, bus line and brief
- [x] every tool, window and menu
- [x] the title is always seen over its town; it used to keep the view of the city just left, sometimes against a wall
- [x] a tanker carries liquids, and no longer machine parts
- [x] all five old cities open, run, save and open again; a short game and the twenty years come to their endings
- [x] random actions over several cities
- [x] the installer and the removal wait up to three seconds for Windows to let go of the program file; the script builds, but the wait has to be tried on Windows
- [ ] **laptop only:** speed in both cities, tests on Windows, installer and removal, sound
- [ ] merge to `main`, when the owner agrees

## Version 2.4.0: five notes from the owner
Asked for on 23/12/2026.
- [x] Follow rides behind the vehicle; drag to look round, and the view swings back
- [x] touchpad: two fingers or a pinch zoom, sideways turns, Shift tilts; the mouse and keys work as before
- [x] the chosen road shows its width at the pointer before the first click, and a layout shows its whole size even where it cannot go
- [x] roads and junctions clear the roads under them, and what they cut is joined up again; tests `anything_can_be_put_anywhere_1` to `_3`, and a longer one that only runs when asked for
- [x] tutorial: a lesson on notices and briefs, and a challenge junction in seven steps, played through in new cities; test `the_tutorial_teaches_cures_that_work`
- [x] all five old cities open and run; 90 tests pass in the cloud
- [ ] **laptop only:** how the touchpad feels, speed while following, installer
- [ ] merge to `main`, when the owner agrees
