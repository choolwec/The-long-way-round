# Job: homes and shops

Most of the city is houses and shops. At present they are plain solids with windows painted by a shader.

**Yours:** `crates/render/assets/models/buildings/home_*.glb`, `tools/models/buildings/home_*.py`, `crates/render/src/houses/homes.rs`.

**How:** keep the solids, their sizes and their painted fronts, and add props to them, or put props in place of small solids. Buildings come in all sizes, so make parts that can be stretched or repeated, and work out their places from `d` (half depth), `w` (half width) and `h`. The building faces +x.

**Make**, in this order
1. `home_door`, `home_window_frame` with sill and burglar bars, `home_porch` with posts and steps, `home_veranda`.
2. `home_ridge` and `home_gutter` (stretched along the roof), `home_chimney`, `home_tank` on its stand, `home_solar_geyser`, `home_dish`, `home_aircon`.
3. `home_wall` (1 m of plastered boundary wall with a coping, to be stretched), `home_gate`, `home_hedge`.
4. Shops: `home_awning`, `home_shop_sign` with a frame and lamps but no words, `home_shutter`, `home_crates`, `home_table` with chairs, `home_umbrella`.
5. Flats: `home_balcony` with railing and washing, `home_stairs` for the outside stair, `home_roof_tank`.
6. Informal houses: `home_sheet_roof` with stones on it, `home_stovepipe`, `home_washing_line`, `home_woodpile`, `home_bucket`. Draw these homes with care and respect: lived in and looked after.
7. Lodges: `home_thatch_edge`, `home_deck` with railing.

**Watch the total.** There are thousands of these buildings. Only things that change the outline from high up get `always`; everything else is near only. Windows on every floor of everything are too many: put frames on the ground floor front and leave the rest to the shader. Give each home two to five props, chosen by its seed.
