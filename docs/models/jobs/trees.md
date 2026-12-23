# Job: trees

Trees fill every view. The present ones are plain blobs.

**Yours:** `crates/render/assets/models/trees`, `tools/models/trees`. Nothing else, and no Rust.

**Make**, in this order: `acacia`, `broadleaf`, `palm`, then `_2` and `_3` of acacia and broadleaf, and `palm_2`.

- `acacia`: about 5.5 m tall and 7 m wide, flat-topped, thin forked trunk, airy layered crown.
- `broadleaf`: about 7 m tall, a full, uneven crown with branches showing below. The game tints one in seven purple as a jacaranda in flower, so the shape must suit both.
- `palm`: about 8 m tall, slightly leaning trunk with rings, arching fronds with leaflets.
- Keep the height and width of the present ones in `crates/render/src/models.rs`, because the game places and scales them by it.

**How**
- Grow the trunk and branches with `sweep`, from a small recursive script with a fixed random seed. `bark` for wood.
- Leaves are real geometry, because there are no see-through textures: many small bent cards and tufts in `close`; clumps of larger folded cards over a dark core in `near`; two or three rough blobs in `far`. Cards need both sides. Colour the inside and underside darker and vary the green a little from card to card, brighter at the top.
- Light passes through `leaf`, and it sways with height, so trunk and leaves must not be split at the base.
- Forests are drawn with `far`, tens of thousands at once: stay near 100 triangles. `near` well under 1,200.
- Check the change from `near` to `far` in the city: the crown must keep its size, colour and density.

When these are good, make bushes and plants as props for later use: `tree_bush`, `tree_hedge` (1 m long, to be stretched along x), `tree_flowers`, `tree_grass`, `tree_aloe`, `tree_stump`.
