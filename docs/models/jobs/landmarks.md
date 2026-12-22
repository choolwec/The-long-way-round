# Job: landmarks

The eleven places the briefs send people to. Each must be known at a glance, from high up and from the street.

**Yours:** `crates/render/assets/models/landmarks`, `tools/models/landmarks`, `crates/render/src/houses/landmarks.rs`.

**How:** `site` draws one landmark within half depth `d`, half width `w` and height `h`; look up the real sizes used in `crates/world` (search for `SiteKind`). Make one whole building for each, at a typical size, and place it with `size` set so that it fits the plot. If a stretched whole looks wrong, split it into a few parts. When the prop is there, leave out the solids it replaces, but keep the paved ground. Draw the old solids when it is missing.

**Make**, in this order: `landmark_stadium` (bowl with rows of seats, roof trusses, floodlights, pitch with stripes and goals), `landmark_hospital` (wards, ambulance porch, a green H as its sign and no red cross, helipad), `landmark_market` (long open halls with a sheet roof, stalls and goods in many colours), `landmark_busstation` (canopies, bays, kiosks), `landmark_university` (brick, arches, clock tower, courtyard), `landmark_school` (low blocks round a yard, flagpole without a flag), `landmark_firestation` (three red doors, drill tower), `landmark_factory` (sawtooth roof, chimneys, pipes, tanks), `landmark_depot` (sheds, docks, containers), `landmark_offices` (civic building with columns and a copper dome), `landmark_lodge` (thatched halls on decks, pool).

There are only a few of each, so spend triangles here: 40,000 to 80,000 in `close`, up to 25,000 in `near`. Windows are real recesses with `glass`, with some `lamp` behind for the night. All of these are `always`.
