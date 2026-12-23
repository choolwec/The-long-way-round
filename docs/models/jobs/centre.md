# Job: centre and industry

Offices, towers and factories make the skyline.

**Yours:** `crates/render/assets/models/buildings/centre_*.glb`, `tools/models/buildings/centre_*.py`, `crates/render/src/houses/centre.rs`, and in `crates/render/src/houses.rs` only `roof_deck` and `roof_kit`.

**How:** keep the solids, their sizes and their painted fronts, and add props to them, or put props in place of small solids. Buildings come in all sizes, so make parts that can be stretched or repeated, and work out their places from `d` (half depth), `w` (half width) and `h`. The building faces +x.

**Make**, in this order
1. `centre_entrance` with canopy, glass doors and steps; `centre_colonnade` (one bay).
2. Rooftops, seen most of all from above: `centre_plant` (chillers and ducts), `centre_lift_house`, `centre_fan`, `centre_dishes`, `centre_mast` with a red `lamp`, `centre_helipad`, `centre_roof_garden`, `centre_solar_row`, `centre_parapet` (1 m, to be stretched), `centre_cleaning_crane`.
3. Fronts of towers: `centre_fin`, `centre_ledge`, `centre_crown` in two kinds, `centre_corner_glass`, `centre_billboard` with an invented picture made of plain shapes.
4. Industry: `centre_sawtooth_roof` (one bay), `centre_silo`, `centre_chimney_stack`, `centre_loading_dock` with roller doors, `centre_pipes`, `centre_vent`, `centre_conveyor`, `centre_container`.
5. Building sites: `centre_tower_crane`, `centre_scaffold` (one bay and floor), `centre_site_hut`. These are placed at the top of `building` in `houses.rs`; that one block is yours too.

Rooftop parts and crowns change the skyline, so they may be `always`, with a very light `far`. Things at street level are near only.
