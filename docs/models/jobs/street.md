# Job: street furniture

Lamps, signs, signals and shelters stand on every road.

**Yours:** `crates/render/assets/models/street/street_*.glb` and the built-in names below, `tools/models/street`, `crates/render/src/roads.rs` (only `furniture`, `lamp`, `sign`, `gantry`, `toll` and new functions beside them), and `Scene::signals` and `Scene::stops` in `crates/render/src/scene.rs`.

**Replace the built-in** `signalhead`, `shelter`, `cone` (done: improve only if you can), `pin` (the map pin of the route planner: keep its shape clear). The signal head looks back along -x, its lamps use `signal` in red, amber and green, and they are what the player reads the junction by, so keep them as large and as high as now.

**Make**, in this order, and place them with `Maker::prop`, keeping today's drawing for when they are missing
1. `street_lamp` and `street_lamp_tall`: the lamp head must stay where it is now, because the pool of light is there.
2. `street_stop`, `street_give_way`, `street_speed`, `street_keep_left`: plain shapes, no words but STOP built from shapes if it looks right.
3. `street_gantry` with blank panels, `street_toll_booth`, `street_barrier_arm`.
4. `street_guardrail` (6 m, to be repeated), `street_railing`, `street_bollard`, `street_kerb_post`.
5. Pavement life, sparse, by a seed of the place and only near: `litter_bin` (made already), `street_bench`, `street_planter`, `street_hydrant`, `street_letter_box`, `street_cabinet`, `street_kiosk`, `street_bicycle_rack`, `street_power_pole` with wires on the edge of town, `street_advert`.
6. Junctions: `street_signal_mast` with an arm over wide roads, if it does not hide the lamps.

Nothing may stand in a lane, on a crossing or in a driveway, and nothing may hide a signal or a vehicle at a junction. Roads are rebuilt while the player drags, so do not do slow work there. The simulation must not know about any of this.
