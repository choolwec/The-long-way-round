# The Long Way Round

A finished single-player traffic game for Windows 11, in Rust. **If this is your first session, follow `HANDOVER.md` from step 1.** All testing and optimising is done on the owner's laptop, from a clone there.

- Build: `cargo build --release -p the-long-way-round`. Test: `cargo test --release --workspace`.
- See a change in the real interface: `cargo run --release -p the-long-way-round --example play -- load:docs/testing/saves/two-years.lwr settle shot:x` (commands at the top of that file).
- Models: `docs/models/STANDARD.md`. The game must look as before without model files or with `LWR_DETAIL=0`.
- Do not run `cargo fmt`: the code keeps its own line lengths, and formatting would bury real changes.
- Do not add, remove or reorder saved fields (postcard). Use `#[serde(skip)]` or the JSON in `extra`. `docs/testing/saves/version-1.lwr` must open.
- The simulation must give the same result from the same seed: no clocks or hash-map order in `core`, `world`, `people`, `traffic`, `city`.
- Measure before and after every optimisation, and record it in `docs/PERFORMANCE.md`. Feel first, smoothness second, looks third.
- Record decisions in `docs/DECISIONS.md` and tick `docs/PROGRESS.md`.
- British English, no emojis, DD/MM/YYYY, ZMW 1,250,000.00.
- The repository is public: no personal details.
