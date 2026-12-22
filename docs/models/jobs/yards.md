# Job: parks, yards and open places

Between the buildings are 22 kinds of plots: parks, plazas, playgrounds, car parks, farms, fuel stations and more.

**Yours:** `crates/render/assets/models/street/yard_*.glb`, `tools/models/street/yard_*.py`, `crates/render/src/yards.rs`.

**How:** each kind is drawn in `build` in `yards.rs`. Put props in place of the small solids, one kind of plot at a time, and add what is missing. The test `plots_kept_from_before_equal_plots_made_afresh` must pass, so choose by the yard's own random numbers and never by the clock or by order.

**Make**, in this order
1. Playground: `yard_slide`, `yard_swing`, `yard_climbing_frame`, `yard_seesaw`, `yard_sandpit`.
2. Plaza and park: `yard_fountain`, `yard_statue` (an abstract one), `yard_bench`, `yard_cafe_set`, `yard_umbrella` (the cloth is `body`, coloured by the game), `yard_bandstand`, `yard_flower_bed`, `yard_picnic_table`.
3. Market stalls: `yard_stall` with goods, in three kinds, cloth in `body`.
4. Fuel station: `yard_pumps`, `yard_fuel_canopy`, `yard_price_sign` without words.
5. Sport: `yard_goal`, `yard_floodlight`, `yard_hoop`, `yard_net`, `yard_small_stand`.
6. Works: `yard_container` (in `body`), `yard_tank`, `yard_transformer`, `yard_pylon`, `yard_heap`, `yard_excavator`, `yard_forklift`, `yard_pallets`.
7. Farm: `yard_barn`, `yard_grain_store`, `yard_tractor`, `yard_windpump`, `yard_fence` (3 m, to be repeated), `yard_maize` (a small patch).
8. `yard_chapel`, `yard_water_tower`, `yard_mast`, `yard_pool_set`, `yard_solar_panel`, `yard_pay_machine`.

Water towers, masts, the chapel, canopies and floodlights are seen from far and may be `always`. The rest is near only.
