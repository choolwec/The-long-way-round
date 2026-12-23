# Job: people, animals and boats

**Yours:** `crates/render/assets/models/life`, `tools/models/life`. Nothing else, and no Rust.

**Make**, in this order: `person`, `person_2`, `person_3`, `person_4`, `cow`, `cow_2`, `bird`, `canoe`, `boat`, `ball`.

- `person`: 1.75 m tall, facing +x, in a relaxed walking pose that also passes for standing, as nothing moves but the whole figure. The shirt or dress is `body` in white and gets its colour from the game; skin, trousers, shoes, hair and bags are `matte`. The four are a man in shirt and trousers, a woman in a long wrap skirt, a woman with a bag in office clothes, and a young person with a backpack. The game also draws children by making them smaller. Natural proportions, hands and a hint of a face; no caricature.
- `near` people are drawn by the hundred: about 500 triangles. `far` under 60.
- `cow`: 1.4 m at the shoulder, long horns, head a little down; its hide is `body` if it is so in `crates/render/src/models.rs`.
- `bird`: wings spread, seen from above; the game makes it larger and smaller as it flies. Under 150 triangles in every level.
- `boat` is the pontoon ferry, `canoe` a dugout with a paddler. Keep the length and waterline of the present ones.
- `ball`: a football.

Keep the sizes and the origin of the present models. When all is good, make props for later use: `life_goat`, `life_dog`, `life_chicken`, `life_bicycle` leaning on its stand, `life_handcart`.
