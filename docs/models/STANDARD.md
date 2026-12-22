# The standard for models

Every model file keeps to this, so that work done by several people or agents at once fits together. A test checks most of it: `cargo test --release -p lwr-render assets`.

## In short

- A model is one binary glTF file, `crates/render/assets/models/<folder>/<name>.glb`. Putting it there is enough: the build finds it, and it is packed into the program.
- It is made by a Python script in `tools/models/<folder>/<name>.py`, which is kept too, so that it can be changed later.
- **A file named after a built-in model replaces it.** Any other file is a **prop**, which appears when code places it by name.
- Without the file, or with detailed models turned off, the game draws what it always drew.

## Shape

| Thing | Rule |
|---|---|
| Unit | 1 metre. Real sizes |
| Axes | x forward, y left, z up, as in Blender. Not turned to glTF's y-up |
| Origin | On the ground, in the middle. Vehicles centred on their length and width |
| Parts | Up to three objects, named exactly `close`, `near` and `far`, not moved, turned or scaled. `near` and `far` are needed |
| Used when | `close` within about 26 m of the camera, `near` to about 170 m, `far` beyond |
| Same size | All three levels fill the same space, so that nothing jumps when they change |
| Colour | On the corners of the faces. No image textures: the game's shaders add grain, dirt and wet |
| Skins, animation, compression | None |

**Most triangles**, for `close` / `near` / `far`. These are limits, not targets. `near` and `far` decide how smooth the game is, so keep them well below where you can.

| Folder | Close | Near | Far |
|---|---|---|---|
| `vehicles` | 14,000 | 2,500 | 300 |
| `trees` | 9,000 | 1,500 | 160 |
| `life` (people, animals, boats) | 5,000 | 900 | 120 |
| `street` | 5,000 | 900 | 120 |
| `buildings` (parts of buildings) | 5,000 | 1,000 | 120 |
| `landmarks` | 90,000 | 25,000 | 3,000 |

A file is at most 8 MB, and a folder 40 MB.

## Names

Small letters, digits and underscores. Names are unique across all folders.

- **To replace a built-in model:** `hatch saloon pickup suv van minibus lorry tanker motorbike bus ambulance recovery acacia broadleaf palm person signalhead shelter cone pin boat canoe bird cow ball puff`.
- **Variants:** `saloon`, `saloon_2`, `saloon_3`. The game mixes them. Two or three are plenty; more cost memory and drawing calls.
- **Props** start with the prefix in the job file, such as `home_veranda`.

## Materials

The name of a material decides how the game treats it: `asphalt paving paint grass concrete dirt metal glass lamp leaf body matte headlamp taillamp indicatorleft indicatorright bark signal roof siren`.

| Material | What the game does |
|---|---|
| `body` | Multiplied by the colour of that one vehicle, shirt or prop. Paint it white, or light grey for shade |
| `leaf` | Multiplied by twice the tree's colour, and sways. Paint it a middling green |
| `glass` | Shiny. Paint it dark |
| `metal` | A little shiny |
| `matte` | Plain paint, plastic, cloth, rubber |
| `lamp` | Glows at night |
| `headlamp`, `taillamp` | Light up at night and when braking |
| `indicatorleft`, `indicatorright` | Blink. Left is +y |
| `siren` | Blinks on an emergency run: red and blue parts in turn |
| `signal` | The three lamps of a traffic light: painted red, amber and green |

## Making one

```bash
tools/models/setup.sh                                  # once: Blender as a Python module, and drawing in software
.venv/bin/python tools/models/street/litter_bin.py     # writes the file and prints its triangles
cargo run --release -p lwr-render --example models -- /tmp/pics litter_bin     # a picture: close, near, far
cargo run --release -p lwr-render --example models -- /tmp/pics folder:street  # a whole folder, and a table of faults
```

`YAW=120` turns the models in the picture, and `HOUR=21` shows them at night with their lights on. Far is built to be seen from far away; do not judge it from close by.

`tools/models/kit.py` has the building blocks: `box` (with rounded edges), `tube`, `lathe`, `loft`, `sweep`, `face`, `join` for copies and mirror images, and `object` for anything made with Blender's own tools. `occlude` darkens corners and undersides: use it on `close` and `near` always. `paint` adds dirt, fading and patterns. `thin` makes a lighter copy. `street/cone.py` and `street/litter_bin.py` are examples: one replaces a built-in model, the other is a prop.

Setup needs an Ubuntu machine with Python 3.11. Making models on Windows has not been tried; the game itself needs none of this.

## Placing a prop

In buildings and yards, `Frame::prop(always, name, [forward, left, up], turn, size, colour)`. Along roads, `Maker::prop`. Both return false when there is no such prop, and the old solids are drawn instead:

```rust
if !f.prop(true, "home_tank", [-d - 1.6, -w * 0.7, 0.0], 0.0, Vec3::ONE, [255; 4]) {
    f.put(true, Shape::Drum, /* as before */);
}
```

- `always` true: drawn from any distance. False: only near the camera, for small things. Use false unless its absence would be seen from high up.
- `size` stretches it along each axis, so one part fits buildings of any width.
- **Do not change the order or number of random draws** (`r.`) that the old code makes, or every town changes its look. For new choices, use `Rng::new(seed ^ something)`.
- Triangles add up: a prop on every house is drawn thousands of times. `play … shot:x` prints the total. The busiest view of `two-years.lwr` was 2.7 million before any models; stay under 5 million with everything in.

## Seeing it in the city

```bash
cargo run --release -p the-long-way-round --example play -- load:docs/testing/saves/two-years.lwr settle shot:high cam:200,-100,0.6,0.5,120 settle shot:street
```

`cam:x,y,yaw,pitch,distance` is in metres and radians. Pictures go to `/tmp/play`. `LWR_DETAIL=0` in front shows the game without detailed models, to compare.
