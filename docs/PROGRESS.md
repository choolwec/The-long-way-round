# Progress
Work on branch `claude/project-thread-k5qn7p`. Push after every commit.
See the bottom of this file for the next step.

- [x] Toolchain: Linux dev, Windows cross-build, software rendering
- [x] Specs (docs/specs)
- [x] core
- [x] world (38 road types, 47 templates, map, edits, blueprints)
- [x] people
- [x] traffic
- [x] city (24 briefs, 20 problem junctions, 25 events, 15 rules, 8 storylines, growth, incidents, money, inspectors, two test bots)
- [x] render
- [x] audio
- [x] app
- [x] integration and tuning (20-year games)
- [x] Windows package (`package/` holds the texts that go with the program)
- [ ] speed, feel and music checked on the target laptop
Balance runs: `cargo run --release -p lwr-city --example term -- <years> <nothing|engineer> <preset 0-2> <seed>`.
Next step: the first session on the target laptop. Graphics speed has only been estimated, because all pictures so far were drawn in software.
