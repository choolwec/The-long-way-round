# Progress
Work on branch `claude/project-thread-k5qn7p`. Push after every commit.
See the bottom of this file for the next step.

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
Next step: the first session on the target laptop. Graphics speed has only been estimated, because all pictures so far were drawn in software.

## Version 2.1: interface and mechanics, then ten testers
Asked for: the best interface and mechanics possible; then ten testers (good and bad users, people trying to break it), at least 30 minutes each, touching everything; then fix what they find.
- [ ] tools: guide lines and alignment; smooth (one-click) curves; bend a road by its middle; raise and lower existing junctions; sweep to demolish or change type; pick a road type from the map; right-click steps back one point; designs and interchanges join roads at their ends; bus line take-back and route preview
- [ ] interface: map in the corner; find (Ctrl+F); saved views; name of what is under the pointer; tabs in the inspector; signal diagram and timeline; notices with filters; notes that do not cover the view; recent road types; small screens
- [ ] traffic: green wave along a street; check lane use, blocked junctions and stuck vehicles
- [ ] ten testers, fixes, second check
- [ ] installer, launcher, old saves, package 2.1.0
