// Depth from the light. `layer` picks the matrix.
struct Pick { layer: vec4u };
@group(1) @binding(0) var<uniform> which: Pick;
