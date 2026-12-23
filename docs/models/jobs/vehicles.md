# Job: vehicles

Cars, vans, lorries and buses are what the player looks at most. Make them the best things in the game.

**Yours:** `crates/render/assets/models/vehicles`, `tools/models/vehicles`. Nothing else, and no Rust.

**Make**, in this order: `minibus` (the blue-and-white shared taxi of the region, a boxy high-roof van), `hatch`, `saloon`, `pickup`, `bus`, `lorry`, `suv`, `van`, `motorbike` (with rider), `tanker`, `ambulance`, `recovery`. Then variants `_2` of hatch, saloon, pickup, suv, minibus and lorry with a clearly different shape or age.

**Lengths**, which a test checks: cars 4.4 m, van and minibus 5.5, ambulance 6.0, recovery 7.2, lorry and tanker 11.5, bus 11.8, motorbike 2.2. `crates/render/src/models.rs` shows the present shapes, wheel places and lamps; keep the wheels on the ground at z = 0.

**Details that count**
- A body with curved panels made by lofting many sections, wheel arches cut out, and shut lines, not a box. Separate wheels with tyre, rim and spokes. Bumpers, grille, mirrors, handles, wipers, number plate without text.
- Dark glass with pillars and, in `close`, seats and a steering wheel seen through gaps where that works; glass is not see-through.
- `headlamp`, `taillamp`, `indicatorleft` and `indicatorright` on the right places at both ends, big enough to be seen from 60 m: they are part of the game. The ambulance and recovery truck need `siren` parts, one red and one blue on the ambulance.
- Painted panels are `body` in white: the game colours them. Traffic drives on the left, so the driver sits on the right, and bus doors are on the left (+y).
- `near` is what most of the traffic is drawn with, thousands at once: aim for 1,200 to 1,800 triangles, and `far` for under 200.
