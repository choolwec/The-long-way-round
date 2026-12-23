struct VIn { @location(0) pos: vec3f, @location(1) nrm: vec4f, @location(2) col: vec4f, @location(3) uv: vec2i };
struct PIn {
    @location(4) pos: vec3f, @location(5) height: f32, @location(6) dir: vec2f, @location(7) half: vec2f,
    @location(8) col: vec4f, @location(9) col2: vec4f, @location(10) style: u32, @location(11) seed: u32,
};
struct VOut {
    @builtin(position) clip: vec4f,
    @location(0) p: vec3f,
    @location(1) n: vec3f,
    @location(2) q: vec3f,                       // metres from the middle of the foot
    @location(3) @interpolate(flat) ln: vec3f,   // local normal
    @location(4) @interpolate(flat) size: vec3f,
    @location(5) @interpolate(flat) col: vec3f,
    @location(6) @interpolate(flat) col2: vec3f,
    @location(7) @interpolate(flat) id: vec2u,
    @location(8) @interpolate(flat) dir: vec2f,
};
fn put(v: VIn, i: PIn) -> VOut {
    var o: VOut;
    let s = vec3f(i.half, i.height);
    o.q = v.pos * s;
    let n = normalize(v.nrm.xyz / s);
    o.ln = n;
    let d = i.dir;
    o.p = i.pos + vec3f(o.q.x * d.x - o.q.y * d.y, o.q.x * d.y + o.q.y * d.x, o.q.z);
    o.n = vec3f(n.x * d.x - n.y * d.y, n.x * d.y + n.y * d.x, n.z);
    o.size = s;
    o.col = srgb(i.col.rgb);
    o.col2 = srgb(i.col2.rgb);
    o.id = vec2u(i.style, i.seed);
    o.dir = d;
    return o;
}
@vertex fn vs(v: VIn, i: PIn) -> VOut {
    var o = put(v, i);
    o.clip = G.view_proj * vec4f(o.p, 1.0);
    return o;
}
// 1 inside a window of the given share of its cell, softened to the pixel.
fn pane(f: vec2f, lo: vec2f, hi: vec2f, w: vec2f) -> f32 {
    let a = smoothstep(lo - w, lo + w, f) * (1.0 - smoothstep(hi - w, hi + w, f));
    return a.x * a.y;
}
// How fronts and roofs are drawn without the fine parts.
fn plain_front(i: VOut) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = i.col;
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let night = G.sun_col.w;
    let wet = G.ground.w;
    let style = i.id.x;
    let seed = f32(i.id.y & 1023u);
    let dirt = textureSample(noise_tex, wrap, (i.p.xy + i.p.zz) / 13.0);
    // Along the wall and up it.
    var u = i.q.y;
    var wide = i.size.y * 2.0;
    if (abs(i.ln.x) < abs(i.ln.y)) { u = i.q.x; wide = i.size.x * 2.0; }
    u += wide * 0.5;
    let z = i.q.z;
    let tall = i.size.z;
    let front = i.ln.x > 0.7;
    let roof = i.ln.z > 0.35;
    let uw = max(fwidth(u), 1e-4);
    let zw = max(fwidth(z), 1e-4);
    var glass = 0.0;
    var cell = vec2f(0.0);
    var lit = 0.45;
    if (roof) {
        switch (style) {
            case 9u: { // tiles in rows
                let r = fract(length(i.q.xy) * 2.6);
                s.albedo *= 0.82 + 0.25 * dirt.r + 0.12 * r * (1.0 - smoothstep(0.2, 0.8, fwidth(length(i.q.xy) * 2.6)));
            }
            case 13u: { // ribbed sheet
                let r = sin(i.q.y * 14.0) * (1.0 - smoothstep(0.05, 0.25, fwidth(i.q.y)));
                s.albedo *= 0.85 + 0.12 * r + 0.25 * (dirt.g - 0.4);
                s.gloss = 0.12;
            }
            case 14u: { s.albedo *= 0.7 + 0.5 * dirt.r; }
            case 12u: { // football pitch
                let q = i.q.xy;
                let h = i.size.xy;
                s.albedo *= 0.9 + 0.2 * step(0.5, fract(q.y / 9.0));
                let e = abs(abs(q) - h * 0.9);
                let line = min(min(e.x + step(h.y * 0.9, abs(q.y)) * 9.0, e.y + step(h.x * 0.9, abs(q.x)) * 9.0), min(abs(q.y), abs(length(q) - 7.0)));
                s.albedo = mix(i.col2, s.albedo, smoothstep(0.1, 0.1 + uw + zw + 0.12, line));
            }
            case 11u: { // seats
                let r = step(0.35, fract(i.q.x * 1.1)) * 0.35;
                s.albedo = mix(i.col2, i.col, r) * (0.8 + 0.3 * dirt.r);
            }
            case 8u: { s.albedo *= 0.85 + dirt.r * 0.25; }
            case 15u: { s.albedo *= 0.8 + dirt.r * 0.35; }
            case 16u: { // marked bays, four rows with aisles
                let row = abs(abs(i.q.x) / i.size.x - 0.46);
                let bay = abs(fract((i.q.y + i.size.y - 0.6) / 2.6) - 0.5) * 2.6;
                let line = (1.0 - smoothstep(0.05, 0.05 + uw + zw + fwidth(i.q.y), 1.3 - bay)) * step(0.1, row) * step(row, 0.45);
                s.albedo = mix(s.albedo * (0.8 + dirt.r * 0.35), i.col2, line * 0.8);
            }
            case 17u: { // lawns between crossing paths
                let q = i.q.xy;
                let walk = min(min(abs(q.x), abs(q.y)), abs(length(q) - 9.0) + 0.35);
                let edge = min(i.size.x - abs(q.x), i.size.y - abs(q.y));
                let path = max(1.0 - smoothstep(1.2, 1.35 + fwidth(walk), walk), 1.0 - smoothstep(1.0, 1.15 + fwidth(edge), edge));
                s.albedo = mix(i.col * (0.75 + dirt.r * 0.5), i.col2 * (0.85 + dirt.g * 0.3), path);
            }
            case 18u: { // rows of plants
                let fade = 1.0 - smoothstep(0.25, 0.9, fwidth(i.q.x));
                let row = smoothstep(0.1, 0.75, sin(i.q.x * 4.4 + dirt.g * 1.2) * 0.5 + 0.5);
                let grown = 0.55 + 0.6 * dirt.r;
                s.albedo = mix(i.col, i.col2 * grown, mix(0.62, row, fade));
            }
            case 19u: { // still water
                s.albedo *= 0.85 + 0.25 * dirt.g;
                s.gloss = 0.85;
            }
            case 20u: { // painted court or panels: a frame and a middle line in each half
                let q = vec2f(i.q.x, abs(i.q.y) - i.size.y * 0.5);
                let h = vec2f(i.size.x * 0.72, i.size.y * 0.4);
                let e = abs(abs(q) - h);
                let inside = step(abs(q.x), h.x + 0.1) * step(abs(q.y), h.y + 0.1);
                let line = min(min(e.x, e.y), min(abs(q.x) + step(h.y * 0.55, abs(q.y)) * 9.0, abs(abs(q.y) - h.y * 0.55)));
                s.albedo = mix(i.col2, s.albedo * (0.88 + dirt.r * 0.2), max(smoothstep(0.05, 0.12 + fwidth(i.q.x) + fwidth(i.q.y), line), 1.0 - inside));
                s.gloss = 0.1;
            }
            default: { s.albedo = mix(vec3f(0.24, 0.23, 0.22), i.col, 0.25) * (0.75 + dirt.r * 0.5); }
        }
        s.albedo *= 1.0 - wet * 0.3;
        s.gloss = max(s.gloss, wet * 0.3);
    } else {
        s.albedo *= 0.86 + 0.24 * dirt.r;
        // Rain streaks and splashes at the foot.
        s.albedo *= 1.0 - 0.25 * exp(-max(z - 0.4, 0.0) * 1.6);
        let ground = z - 0.4;
        switch (style) {
            case 0u: {
                let r = sin(u * 22.0) * (1.0 - smoothstep(0.03, 0.14, uw));
                s.albedo *= 1.0 + 0.06 * r;
                let n = max(floor(wide / 3.2), 1.0);
                let f = vec2f(fract(u / wide * n), ground / 2.4);
                cell = vec2f(floor(u / wide * n), 0.0);
                let w = vec2f(uw / wide * n, zw / 2.4);
                if (front && cell.x < 0.5) {
                    s.albedo = mix(s.albedo, i.col2 * 0.8, pane(f, vec2f(0.3, 0.0), vec2f(0.62, 0.84), w));
                } else {
                    glass = pane(f, vec2f(0.34, 0.42), vec2f(0.66, 0.78), w);
                }
                lit = 0.35;
            }
            case 1u: {
                let n = max(floor(wide / 3.4), 1.0);
                let f = vec2f(fract(u / wide * n), fract(ground / 3.0));
                cell = vec2f(floor(u / wide * n), floor(ground / 3.0));
                let w = vec2f(uw / wide * n, zw / 3.0);
                let door = front && cell.y < 0.5 && cell.x == floor(n * 0.5);
                if (door) {
                    s.albedo = mix(s.albedo, i.col2 * 0.7, pane(f, vec2f(0.33, 0.0), vec2f(0.64, 0.72), w));
                } else {
                    let frame = pane(f, vec2f(0.2, 0.28), vec2f(0.8, 0.76), w);
                    glass = pane(f, vec2f(0.24, 0.32), vec2f(0.76, 0.72), w) * (1.0 - pane(f, vec2f(0.485, 0.3), vec2f(0.515, 0.75), w));
                    s.albedo = mix(s.albedo, vec3f(0.75), frame * 0.7);
                }
                lit = 0.55;
            }
            case 2u: { // flats with balconies
                let n = max(floor(wide / 3.6), 1.0);
                let f = vec2f(fract(u / wide * n), fract(ground / 3.0));
                cell = vec2f(floor(u / wide * n), floor(ground / 3.0));
                let w = vec2f(uw / wide * n, zw / 3.0);
                let balcony = abs(i.ln.x) > 0.7 && (u32(cell.x) & 1u) == 0u;
                glass = pane(f, select(vec2f(0.25, 0.32), vec2f(0.18, 0.06), balcony), vec2f(0.78, 0.78), w);
                let rail = pane(f, vec2f(0.05, 0.02), vec2f(0.95, 0.36), w);
                if (balcony) {
                    s.albedo = mix(s.albedo, i.col2, rail * 0.9);
                    glass *= 1.0 - rail;
                    s.albedo *= 1.0 - 0.35 * pane(f, vec2f(0.05, 0.78), vec2f(0.95, 0.98), w);
                }
                s.albedo *= 1.0 - 0.2 * pane(f, vec2f(-1.0, -0.02), vec2f(2.0, 0.03), w);
                lit = 0.6;
            }
            case 3u: { // shops below, rooms above
                if (ground < 3.5) {
                    let n = max(floor(wide / 4.6), 1.0);
                    let f = vec2f(fract(u / wide * n), ground / 3.5);
                    cell = vec2f(floor(u / wide * n), 99.0);
                    let w = vec2f(uw / wide * n, zw / 3.5);
                    if (front || abs(i.ln.y) > 0.7) {
                        glass = pane(f, vec2f(0.06, 0.1), vec2f(0.94, 0.78), w) * (1.0 - pane(f, vec2f(0.49, 0.1), vec2f(0.51, 0.78), w));
                    }
                    lit = 0.8;
                    s.albedo = mix(s.albedo, i.col2, 0.25);
                } else {
                    let n = max(floor(wide / 3.0), 1.0);
                    let f = vec2f(fract(u / wide * n), fract((ground - 3.5) / 3.1));
                    cell = vec2f(floor(u / wide * n), floor((ground - 3.5) / 3.1));
                    let w = vec2f(uw / wide * n, zw / 3.1);
                    glass = pane(f, vec2f(0.22, 0.28), vec2f(0.78, 0.8), w);
                    s.albedo = mix(s.albedo, i.col2, 0.6 * pane(f, vec2f(0.16, 0.18), vec2f(0.84, 0.25), w));
                    lit = 0.35;
                }
            }
            case 4u: { // offices with window bands and piers
                let n = max(floor(wide / 2.4), 1.0);
                let f = vec2f(fract(u / wide * n), fract(ground / 3.4));
                cell = vec2f(floor(u / wide * n * 0.5), floor(ground / 3.4));
                let w = vec2f(uw / wide * n, zw / 3.4);
                glass = pane(f, vec2f(0.1, 0.26), vec2f(0.9, 0.84), w);
                s.albedo = mix(s.albedo, i.col2, 0.5 * pane(f, vec2f(-1.0, 0.86), vec2f(2.0, 0.96), w));
                lit = 0.3;
            }
            case 5u: { // glass tower
                let n = max(floor(wide / 1.6), 1.0);
                let f = vec2f(fract(u / wide * n), fract(z / 3.6));
                cell = vec2f(floor(u / wide * n / 3.0), floor(z / 3.6));
                let w = vec2f(uw / wide * n, zw / 3.6);
                let mull = 1.0 - pane(f, vec2f(0.05, 0.05), vec2f(0.95, 0.97), w);
                glass = 1.0 - mull;
                s.albedo = mix(i.col, i.col2, mull);
                let spandrel = pane(f, vec2f(-1.0, 0.0), vec2f(2.0, 0.22), w);
                s.albedo = mix(s.albedo, i.col * 0.8, spandrel);
                glass *= 1.0 - spandrel * 0.6;
                lit = 0.3;
            }
            case 6u: { // sheds
                let r = sin(u * 13.0) * (1.0 - smoothstep(0.05, 0.22, uw));
                s.albedo *= 1.0 + 0.09 * r;
                s.gloss = 0.08;
                let band = pane(vec2f(0.5, z / tall), vec2f(-1.0, 0.8), vec2f(2.0, 0.9), vec2f(1.0, zw / tall));
                s.albedo = mix(s.albedo, i.col2, band * 0.8);
                let n = max(floor(wide / 9.0), 1.0);
                let f = vec2f(fract(u / wide * n), ground / 4.6);
                let w = vec2f(uw / wide * n, zw / 4.6);
                if (front) {
                    let d = pane(f, vec2f(0.25, 0.0), vec2f(0.75, 0.95), w);
                    let slat = 0.9 + 0.1 * sin(z * 24.0) * (1.0 - smoothstep(0.05, 0.13, zw));
                    s.albedo = mix(s.albedo, i.col2 * 1.15 * slat, d);
                }
                cell = vec2f(floor(u / 3.0), 7.0);
                let hi = vec2f(fract(u / 3.0), z / tall);
                glass = pane(hi, vec2f(0.1, 0.64), vec2f(0.9, 0.74), vec2f(uw / 3.0, zw / tall)) * step(6.0, tall);
                lit = 0.6;
            }
            case 7u: { // lodge
                let n = max(floor(wide / 3.8), 1.0);
                let f = vec2f(fract(u / wide * n), fract(ground / 3.0));
                cell = vec2f(floor(u / wide * n), floor(ground / 3.0));
                let w = vec2f(uw / wide * n, zw / 3.0);
                glass = pane(f, vec2f(0.2, 0.08), vec2f(0.8, 0.74), w);
                let post = 1.0 - pane(f, vec2f(0.05, -1.0), vec2f(0.95, 2.0), w);
                s.albedo = mix(s.albedo, i.col2, post);
                lit = 0.7;
            }
            case 10u: { // building site: slabs and columns
                let f = vec2f(fract(u / 4.0), fract(z / 3.2));
                let w = vec2f(uw / 4.0, zw / 3.2);
                let open = pane(f, vec2f(0.08, 0.1), vec2f(0.92, 1.1), w);
                s.albedo = mix(s.albedo, vec3f(0.06, 0.055, 0.05), open * 0.85);
                let net = step(0.6, hash21(vec2f(floor(u / 4.0), floor(z / 3.2) + seed)));
                s.albedo = mix(s.albedo, vec3f(0.08, 0.22, 0.12), net * open * 0.8);
            }
            case 13u: {
                let r = sin(u * 16.0) * (1.0 - smoothstep(0.05, 0.2, uw));
                s.albedo *= 1.0 + 0.1 * r;
            }
            default: {}
        }
    }
    if (glass > 0.0) {
        let h = hash21(cell + vec2f(seed, f32(i.id.x) * 7.0));
        // Different rooms, blinds and curtains.
        var pane_col = mix(vec3f(0.02, 0.028, 0.035), i.col * 0.35, 0.3 * h);
        if (style == 5u) { pane_col = i.col * 0.35; }
        s.albedo = mix(s.albedo, pane_col, glass);
        s.gloss = glass * 0.95;
        // More rooms are lit in the evening than before dawn.
        let on = step(h, lit * night);
        let warm = mix(vec3f(1.0, 0.72, 0.4), vec3f(0.85, 0.92, 1.0), step(0.75, fract(h * 17.0)));
        s.glow = warm * glass * on * (0.55 + fract(h * 31.0) * 0.8) * night;
    }
    return s;
}
// ------------------------------------------------------------------ the fine parts
// 1 inside a box, softened to the pixel; `k` is half of one divided by the size of a pixel.
fn cut(f: vec2f, lo: vec2f, hi: vec2f, k: vec2f) -> f32 {
    let a = saturate((f - lo) * k + 0.5) * saturate((hi - f) * k + 0.5);
    return a.x * a.y;
}
// Many different numbers from one, 0 to 1.
fn more(h: f32, k: f32) -> f32 { return fract(h * k); }
// Cloth, crates and goods: strong colours, a little faded.
fn cloth(h: f32) -> vec3f {
    let c = abs(fract(h + vec3f(0.02, 0.36, 0.62)) * 2.0 - 1.0);
    return mix(vec3f(0.52, 0.44, 0.33), c * c * 1.15, 0.25 + 0.4 * fract(h * 5.3));
}
// The room behind a pane, as a box seen through it. q: metres in the cell; d: metres sideways for each metre in.
fn room(q: vec2f, d: vec2f, size: vec2f, deep: f32, h: f32) -> vec3f {
    let gone = select(size - q, q, d < vec2f(0.0)) / max(abs(d), vec2f(1e-3));
    let t = max(min(deep, min(gone.x, gone.y)), 0.0);
    let at = q + d * t;
    var c = mix(vec3f(0.72, 0.64, 0.5), cloth(more(h, 13.0)), 0.35);
    if (t == gone.y) {
        c = select(vec3f(0.75), vec3f(0.23, 0.15, 0.10), d.y < 0.0);
    } else if (t == deep) {
        // Something dark stands against the far wall, and a picture hangs over it.
        let x = at.x / size.x - 0.2 - 0.5 * more(h, 29.0);
        if (abs(x) < 0.17 && at.y < 0.9 + more(h, 41.0)) { c = vec3f(0.16, 0.09, 0.05); }
        if (abs(x + 0.33) < 0.07 && abs(at.y - 1.7) < 0.25) { c = vec3f(0.42, 0.30, 0.16); }
    } else {
        c *= 0.7;
    }
    return c / (1.0 + t * 0.26);
}
// Crates, bolts of cloth and tins on shelves, a pace or two behind a shop window.
fn goods(q: vec2f, d: vec2f, size: vec2f, h: f32, foot: f32) -> vec3f {
    let soft = 1.0 - smoothstep(0.10, 0.30, foot);
    // The low shelf right behind the window, then the high one further back. What stands in front hides the rest.
    for (var k = 0; k < 2; k++) {
        let at = q + d * select(1.9, 0.7, k == 0);
        let g = at / select(vec2f(0.34, 0.52), vec2f(0.46, 0.40), k == 0);
        let id = floor(g);
        let tall = select(4.0, 2.0, k == 0);
        if (id.y >= tall || at.x < 0.0 || at.x > size.x) { continue; }
        // Goods of one kind lie together.
        let kind = hash21(vec2f(floor(id.x / 3.0) + h * 57.0, id.y + f32(k) * 9.0));
        let e = more(kind + id.x * 0.381, 7.7);
        let f = fract(g);
        if (soft < 0.5 || (f.y < 0.35 + e * 0.5 && abs(f.x - 0.5) < 0.34 + 0.13 * more(e, 7.0) && e > 0.2 && id.y < tall - step(0.6, kind))) {
            return cloth(kind) * (0.65 + 0.5 * f.y) * (0.75 + 0.5 * more(e, 19.0));
        }
        if (f.y > 0.94 && id.y < tall - 1.0) { return vec3f(0.33, 0.24, 0.16); }
    }
    return room(q, d, size, 4.5, h);
}
// An opening in the wall. Its shape and its sort are packed into one number each, which keeps few registers busy and lets the
// graphics chip work on more points at once.
struct Open {
    f: vec2f,      // metres in the cell
    size: vec2f,   // metres of the cell
    cell: vec2f,
    box: u32,      // lower and upper corner as shares of the cell
    sort: u32,     // kind, then depth in centimetres, share of lit rooms in hundredths, panes side by side
};
// 1 window, 2 door, 3 shop window, 4 office band, 5 glass wall, 6 roller door.
fn kind(o: Open) -> u32 { return o.sort & 7u; }
fn box(x0: f32, y0: f32, x1: f32, y1: f32) -> u32 { return pack4x8unorm(vec4f(x0, y0, x1, y1)); }
fn sort(kind: u32, sunk: u32, lit: u32, bars: u32) -> u32 { return kind | (sunk << 8u) | (lit << 16u) | (bars << 24u); }
// Doors and windows stand where `plain_front` has them.
fn opening(i: VOut, u: f32, z: f32, wide: f32) -> Open {
    let ground = z - 0.4;
    let front = i.ln.x > 0.7;
    // How wide a cell is meant to be, how high, and where the first one starts.
    var step_w = 4.0;
    var tall = 3.0;
    var foot = 0.4;
    switch (i.id.x) {
        case 0u: { step_w = 3.2; tall = 2.4; }
        case 1u: { step_w = 3.4; }
        case 2u: { step_w = 3.6; }
        case 3u: {
            if (ground < 3.5) { step_w = 4.6; tall = 3.5; } else { step_w = 3.0; tall = 3.1; foot = 3.9; }
        }
        case 4u: { step_w = 2.4; tall = 3.4; }
        case 5u: { step_w = 1.6; tall = 3.6; foot = 0.0; }
        case 6u: { if (front && ground < 4.6) { step_w = 9.0; tall = 4.6; } else { step_w = 3.0; tall = i.size.z; foot = 0.0; } }
        case 7u: { step_w = 3.8; }
        case 10u: { tall = 3.2; foot = 0.0; }
        default: {}
    }
    var o: Open;
    o.size = vec2f(wide / max(floor(wide / step_w), 1.0), tall);
    if (i.id.x == 10u || (i.id.x == 6u && foot == 0.0)) { o.size.x = step_w; }
    let at = vec2f(u, z - foot);
    o.cell = floor(at / o.size);
    o.f = at - o.cell * o.size;
    switch (i.id.x) {
        case 0u: {
            if (o.cell.y > 0.0) {
            } else if (front && o.cell.x < 0.5) {
                o.box = box(0.3, 0.0, 0.62, 0.84); o.sort = sort(2u, 7u, 0u, 1u);
            } else {
                o.box = box(0.34, 0.42, 0.66, 0.78); o.sort = sort(1u, 10u, 35u, 2u);
            }
        }
        case 1u: {
            if (front && o.cell.y < 0.5 && o.cell.x == floor(floor(wide / 3.4) * 0.5)) {
                o.box = box(0.33, 0.0, 0.64, 0.72); o.sort = sort(2u, 14u, 0u, 1u);
            } else {
                o.box = box(0.21, 0.30, 0.79, 0.74); o.sort = sort(1u, 14u, 55u, 3u);
            }
        }
        case 2u: { o.box = box(0.25, 0.32, 0.78, 0.78); o.sort = sort(1u, 14u, 60u, 2u); }
        case 3u: {
            if (ground < 3.5) {
                let odd = u32(o.cell.x) + i.id.y;
                o.cell.y = 99.0;
                if (front || abs(i.ln.y) > 0.7) {
                    if (front || odd % 3u != 0u) { o.box = box(0.06, 0.1, 0.94, 0.78); o.sort = sort(3u, 22u, 80u, 4u); }
                } else if (o.cell.x == 1.0) {
                    // Round the back: a barred window high up, and a door to the yard.
                    o.box = box(0.26, 0.0, 0.50, 0.63); o.sort = sort(2u, 14u, 0u, 1u);
                } else if (odd % 2u == 0u) {
                    o.box = box(0.32, 0.52, 0.62, 0.74); o.sort = sort(1u, 14u, 80u, 2u);
                    o.cell.y = 0.0;
                }
            } else {
                o.box = box(0.22, 0.28, 0.78, 0.8); o.sort = sort(1u, 14u, 35u, 2u);
            }
        }
        case 4u: { o.box = box(0.1, 0.26, 0.9, 0.84); o.sort = sort(4u, 30u, 30u, 2u); o.cell.x = floor(o.cell.x * 0.5); }
        case 5u: { o.box = box(0.05, 0.05, 0.95, 0.97); o.sort = sort(5u, 10u, 30u, 1u); }
        case 6u: {
            if (foot > 0.0) {
                o.box = box(0.25, 0.0, 0.75, 0.95); o.sort = sort(6u, 28u, 0u, 1u);
            } else if (i.size.z > 6.0 && z > 0.6 * i.size.z) {
                o.box = box(0.1, 0.64, 0.9, 0.74); o.sort = sort(4u, 8u, 60u, 4u);
            }
        }
        case 7u: { o.box = box(0.2, 0.08, 0.8, 0.74); o.sort = sort(1u, 50u, 70u, 3u); }
        default: {}
    }
    return o;
}
// The wall between the openings, as it looks from any distance: one read, and no sums that a pixel could not show.
fn wall(i: VOut, o: Open, u: f32, z: f32, own: f32, dirt: vec4f, dusty: f32, k2: vec2f) -> vec3f {
    let ground = z - 0.4;
    // The end of a tiled gable is wall, not roof.
    var c = select(i.col, i.col2, i.id.x == 9u) * (0.80 + 0.30 * dirt.r);
    c *= mix(vec3f(1.0), vec3f(0.90, 0.88, 0.80), smoothstep(0.40, 0.70, dirt.b));
    c = mix(c, vec3f(0.33, 0.175, 0.095), dusty * 0.62);
    // Painted parts: how much of them covers this point, and their colour.
    var part = 0.0;
    var paint = i.col2;
    switch (i.id.x) {
        case 2u: {
            // The edge of each floor shows as a line, with a shadow under it.
            c *= 1.0 - 0.22 * saturate((0.06 - o.f.y) * k2.y + 0.5);
        }
        case 3u: {
            if (ground >= 3.5) {
                part = 0.6 * cut(o.f, vec2f(0.17, 0.18) * o.size, vec2f(0.83, 0.25) * o.size, k2);
            } else {
                part = 0.35;
                if (kind(o) == 3u && own < 0.75) {
                    // Each shop paints its own piece of wall.
                    let plinth = saturate((0.95 - o.f.y) * k2.y + 0.5) * saturate((min(o.f.x, o.size.x - o.f.x) - 0.12) * k2.x + 0.5);
                    if (plinth > 0.0) {
                        paint *= mix(vec3f(1.0), 0.45 + 1.2 * fract((o.cell.x * 0.7549 + own * 57.0) * vec3f(1.0, 1.7, 2.3)), plinth);
                        part = mix(part, 0.75 - dusty * 0.3, plinth);
                    }
                }
            }
        }
        case 4u: { part = 0.5 * saturate((o.f.y - 0.88 * 3.4) * k2.y + 0.5) * saturate((0.97 * 3.4 - o.f.y) * k2.y + 0.5); }
        case 6u: { part = 0.8 * saturate((0.05 * i.size.z - abs(z - 0.85 * i.size.z)) * k2.y + 0.5); }
        case 7u: { part = saturate((0.05 * o.size.x - min(o.f.x, o.size.x - o.f.x)) * k2.x + 0.5); }
        default: {}
    }
    return mix(c, paint * (0.85 + 0.25 * dirt.r), part);
}
// Openings seen from further off than about 120 m: flat, in the colours that the near ones have on average. The near ones turn
// into this as `near` goes to 0, so nothing jumps.
fn far_pane(i: VOut, kind: u32, h: f32) -> vec3f {
    let back = mix(vec3f(0.02, 0.026, 0.032), i.col * 0.35, 0.3 * h);
    if (kind == 5u) { return i.col * (0.42 + 0.22 * more(h, 7.0)); }
    if (kind == 3u) { return mix(back, cloth(more(h, 57.0)) * 0.3, 0.35); }
    // Pale curtains in every other window.
    return mix(back, vec3f(0.16, 0.15, 0.12), 0.5 * step(more(h, 43.0), 0.55));
}
// Frames and one bar in the middle, seen from further off: paler the smaller they are. `f` in the opening from corner to corner.
fn far_frames(f: vec2f, span: vec2f, kind: u32, k2: vec2f) -> f32 {
    let b = min(f, span - f);
    let bar = select(0.0, saturate((0.03 - abs(f.x - 0.5 * span.x)) * k2.x + 0.5) * min(0.12 * k2.x, 1.0), kind == 1u);
    return min(max(1.0 - saturate((min(b.x, b.y) - 0.055) * k2.x * 2.0), bar), 0.12 * k2.x + select(0.08, -0.04, kind == 5u));
}
fn frame_of(i: VOut, kind: u32, own: f32) -> vec3f {
    if (kind == 5u) { return i.col2 * 0.8; }
    if (i.id.x == 6u) { return vec3f(0.3); }
    if (kind == 4u) { return vec3f(0.07); }
    if (i.id.x == 7u) { return vec3f(0.17, 0.085, 0.04); }
    return select(select(vec3f(0.62), vec3f(0.055, 0.05, 0.045), own > 0.45), vec3f(0.17, 0.085, 0.04), own > 0.75);
}
const RUST = vec3f(0.24, 0.105, 0.045);
// `far` leaves out everything that is only seen near by, for pieces of the map far away.
fn fine_front(i: VOut, to: vec3f, dist: f32, far: bool) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let night = G.sun_col.w;
    let style = i.id.x;
    let seed = f32(i.id.y & 1023u);
    let own = hash21(vec2f(seed, 3.7));   // one number for the whole building
    let along = abs(i.ln.x) < abs(i.ln.y);
    let wide = 2.0 * select(i.size.y, i.size.x, along);
    let u = select(i.q.y, i.q.x, along) + wide * 0.5;
    let z = i.q.z;
    let tall = i.size.z;
    let ground = z - 0.4;
    let w = max(vec2f(fwidth(u), fwidth(z)), vec2f(1e-4));
    let k2 = 0.5 / w;
    let near = select(1.0 - smoothstep(75.0, 120.0, dist), 0.0, far);

    // Plaster: never one flat colour, with red dust at the foot.
    let dirt = textureSample(noise_tex, wrap, (vec2f(u, z) + seed * 3.1) / 17.0);
    let dusty = exp(-max(ground, 0.0) * (1.1 + dirt.g * 1.6)) * (0.35 + 0.45 * dirt.b) * select(1.0, select(0.0, 0.5, style == 8u), style == 9u || style == 8u);
    var o = opening(i, u, z, wide);
    var kind = o.sort & 7u;
    // A window that the top of the wall would cut off is left out.
    if ((kind == 1u || kind == 4u) && style != 6u && z + f32(o.box >> 24u) / 255.0 * o.size.y - o.f.y > tall - 0.1) { kind = 0u; }
    s.albedo = wall(i, o, u, z, own, dirt, dusty, k2);
    let balcony = style == 2u && abs(i.ln.x) > 0.7 && (u32(max(o.cell.x, 0.0)) & 1u) == 0u && z - o.f.y + 2.7 < tall;
    if (style == 6u) { s.gloss = 0.08; }

    if (near <= 0.0) {
        // ---- far
        if (style == 10u) {
            // Building site: open floors, some behind a net.
            let open = cut(o.f, vec2f(0.32, 0.32), vec2f(3.68, 3.6), k2);
            s.albedo = mix(s.albedo, vec3f(0.14, 0.13, 0.115), open);
            s.albedo = mix(s.albedo, vec3f(0.07, 0.18, 0.10), step(0.6, hash21(vec2f(o.cell.x, o.cell.y + seed))) * open * 0.85);
        } else if (style == 13u || style == 6u) {
            s.albedo = mix(s.albedo, RUST, 0.6 * smoothstep(0.62, 0.88, 0.3 + dirt.g * 0.4 + 0.12 * exp(-ground * 1.5)));
        }
        if (balcony) {
            let hole = cut(o.f, vec2f(0.06, 0.03) * o.size, vec2f(0.94, 0.90) * o.size, k2);
            s.albedo *= 1.0 - 0.32 * hole;
        }
        if (kind != 0u) {
            let share = select(unpack4x8unorm(o.box), vec4f(0.18, 0.05, 0.78, 0.72), balcony);
            let hole = cut(o.f, share.xy * o.size, share.zw * o.size, k2);
            if (hole > 0.0) {
                let h = hash21(o.cell + vec2f(seed, f32(style) * 7.0));
                if (kind == 2u) {
                    s.albedo = mix(s.albedo, i.col2 * 0.72, hole);
                } else if (kind == 6u || (kind == 3u && h > 0.90 - 0.42 * step(0.5, night))) {
                    let c = select(i.col2 * 1.08, mix(vec3f(0.33, 0.34, 0.34), cloth(more(h, 23.0)), 0.55 * step(0.5, more(h, 11.0))), kind == 3u);
                    s.albedo = mix(s.albedo, c * (0.8 + 0.3 * dirt.r), hole);
                } else {
                    let glass = hole * (1.0 - far_frames(o.f - share.xy * o.size, (share.zw - share.xy) * o.size, kind, k2));
                    let edge = select(0.0, saturate((0.79 - o.f.y) * k2.y + 0.5), kind == 5u);
                    s.albedo = mix(s.albedo, frame_of(i, kind, own), hole);
                    s.albedo = mix(s.albedo, mix(far_pane(i, kind, h), i.col * 0.55, edge), glass);
                    s.gloss = max(s.gloss * (1.0 - hole), glass * 0.95);
                    s.metal = glass * select(0.05, 0.30, kind == 5u);
                    let tilt = (more(h, 97.0) - 0.5) * select(0.05, 0.09, kind == 5u) * glass;
                    s.n = normalize(s.n + vec3f(-s.n.y, s.n.x, 0.5) * tilt);
                    if (night > 0.0) {
                        let who = select(h, hash21(vec2f(floor(o.cell.x / 3.0), o.cell.y) + vec2f(seed, 35.0)), kind == 5u);
                        var lit = f32((o.sort >> 16u) & 255u) * 0.01;
                        var warm = mix(vec3f(1.0, 0.72, 0.40), vec3f(0.85, 0.92, 1.0), step(0.78, more(who, 17.0)));
                        if (kind >= 4u) { lit *= 0.35 + 1.3 * hash21(vec2f(o.cell.y, seed * 1.3)); warm = mix(warm, vec3f(1.0, 0.90, 0.72), 0.5); }
                        s.glow = warm * (0.80 + 0.9 * more(who, 31.0) * more(who, 31.0)) * 0.72 * glass * (1.0 - edge) * step(who, lit * night) * night;
                    }
                }
            }
            if (balcony) {
                let r = cut(o.f, vec2f(0.04, 0.0) * o.size, vec2f(0.96, 0.34) * o.size, k2) * select(1.0, 0.62, own > 0.4);
                s.albedo = mix(s.albedo, i.col2 * (0.82 + 0.25 * dirt.r), r);
                s.glow *= 1.0 - r;
                s.gloss *= 1.0 - r;
            }
        }
        s.albedo *= 1.0 - G.ground.w * 0.22 * (1.0 - min(s.gloss, 1.0));
        return s;
    }

    // ---- near
    // The order below matters: what is worked out late keeps no register busy before.
    let foot = max(w.x, w.y);
    let d = i.dir;
    let side = select(vec3f(-d.y, d.x, 0.0), vec3f(d, 0.0), along);
    // Dark runs from the top and below the sills, and the grain of the plaster closer still.
    let runs = textureSampleLevel(grit_tex, wrap, vec2f(u / 11.0 + seed * 0.37, z / 38.0), log2(max(w.x * 46.5, w.y * 13.5))).b;
    let run = smoothstep(0.42, 0.85, runs) * near;
    s.albedo *= 1.0 - 0.38 * run * exp(-max(tall - z, 0.0) * 0.55);
    let close = 1.0 - smoothstep(35.0, 65.0, dist);
    if (close > 0.0) {
        let g = grit(vec2f(u + seed, z), 2.7, log2(foot));
        s.albedo *= 1.0 + ((g.r - 0.5) * 0.30 - g.g * 0.16) * close;
    }
    switch (style) {
        case 0u: {
            if (own > 0.42) {
                // Blocks laid in courses.
                let fade = near * (1.0 - smoothstep(0.03, 0.10, foot));
                if (fade > 0.0) {
                    let row = floor(z / 0.21);
                    let b = vec2f(u / 0.42 + fract(row * 0.5), z / 0.21);
                    s.albedo *= 1.0 + fade * (fract(dot(floor(b), vec2f(3.754877, 7.569840)) * 1.37) - 0.5) * 0.16;
                    let g = saturate(1.0 - (0.5 - abs(fract(b) - 0.5)) * vec2f(0.42, 0.21) / (foot + 0.013));
                    s.albedo *= 1.0 - fade * 0.28 * max(g.x, g.y);
                }
            } else {
                let r = 1.0 - smoothstep(0.03, 0.10, foot);
                if (r > 0.0) { s.n = normalize(s.n + side * cos(u * 42.0) * 0.45 * r * near); }
                s.albedo = mix(s.albedo, RUST, 0.65 * near * smoothstep(0.55, 0.8, runs * 0.55 + dirt.g * 0.45 + 0.12 * exp(-ground)));
            }
        }
        case 6u: {
            let r = 1.0 - smoothstep(0.05, 0.16, foot);
            if (r > 0.0) { s.n = normalize(s.n + side * cos(u * 25.0) * 0.5 * r * near); }
            // Sheets overlap, and rust creeps up from the ground and down from the bolts.
            let up = fract(z / 3.1);
            let sheet = hash21(vec2f(floor(u / 0.9), floor(z / 3.1) + seed));
            let lap = saturate(1.0 - abs(up - 0.02) * 3.1 / (0.03 + foot));
            s.albedo *= 1.0 + ((sheet - 0.5) * 0.12 - lap * 0.2) * near;
            s.albedo = mix(s.albedo, RUST, 0.6 * smoothstep(0.62, 0.87, mix(0.5, runs, near) * 0.6 + dirt.g * 0.4 + 0.14 * exp(-ground * 1.5) + 0.08 * near * max(1.0 - up * 5.0, 0.0)));
        }
        case 10u: {
            // Building site: you look right into the open floors.
            let into = vec2f(dot(to, side), to.z) / max(-dot(to, i.n), 0.14 * dist);
            let open = cut(o.f, vec2f(0.32, 0.32), vec2f(3.68, 3.6), k2);
            let r = mix(0.29, room(o.f, into, vec2f(4.0, 3.1), 7.0, 0.3).g, near);
            s.albedo = mix(s.albedo, vec3f(0.26, 0.24, 0.21) * (0.25 + r), open);
            let net = step(0.6, hash21(vec2f(o.cell.x, o.cell.y + seed)));
            s.albedo = mix(s.albedo, vec3f(0.08, 0.22, 0.12) * (0.8 + 0.3 * near * sin(u * 5.0 + dirt.r * 6.0)), net * open * 0.85);
        }
        case 13u: {
            let r = 1.0 - smoothstep(0.04, 0.14, foot);
            if (r > 0.0) { s.n = normalize(s.n + side * cos(u * 22.0) * 0.55 * r * near); }
            s.albedo = mix(s.albedo, RUST, 0.6 * smoothstep(0.62, 0.88, mix(0.5, runs, near) * 0.6 + dirt.g * 0.4 + 0.12 * exp(-ground * 1.5)));
        }
        default: {}
    }
    let share = unpack4x8unorm(o.box);
    var lo = share.xy * o.size;
    var hi = share.zw * o.size;
    let depth = f32((o.sort >> 8u) & 255u) * 0.01;
    // Nothing is left to do on bare wall away from an opening.
    let away = max(lo - o.f, o.f - hi);
    let below = lo.y - o.f.y;
    if (kind == 0u || (!balcony && (away.x > 0.2 || o.f.y > hi.y + 0.2 || (below > 0.25 && (kind != 1u || style == 7u))))) {
        s.albedo *= 1.0 - G.ground.w * 0.22;
        return s;
    }
    // Metres sideways and up for each metre behind the wall, for the eye and for the sun.
    let into = vec2f(dot(to, side), to.z) / max(-dot(to, i.n), 0.14 * dist);
    let ln = dot(G.sun.xyz, i.n);
    let sunny = 0.62 * smoothstep(0.0, 0.12, ln) * min(G.sun.w * 0.5, 1.0) * near;
    let sun = vec2f(dot(G.sun.xyz, side), G.sun.z) / max(ln, 0.14);
    var f = o.f;
    var mask = 1.0;
    var rail = 0u;                // drawn last, before everything: colour and share in one number
    if (balcony) {
        // Sunk into the wall: its back wall holds the window.
        let a = vec2f(0.06, 0.03) * o.size;
        let b = vec2f(0.94, 0.90) * o.size;
        let deep = 1.15 * near;
        let q = f + into * deep;
        let hole = cut(f, a, b, k2);
        let back = cut(q, a, b, k2);
        let shone = cut(q + sun * deep, a, b, k2 / (1.0 + k2 * 0.08));
        let top = smoothstep(b.y - 1.4, b.y, q.y);
        let inner = s.albedo * mix(vec3f(select(0.55, 0.9, q.y < a.y) * (1.0 - 0.45 * step(b.y, q.y))), vec3f(0.74 - 0.20 * top), back) * (1.0 - sunny * (1.0 - shone));
        // The rail in front, solid or of bars, with washing over some.
        let r = cut(f, vec2f(0.04, 0.0) * o.size, vec2f(0.96, 0.34) * o.size, k2);
        if (r > 0.0) {
            let h = hash21(o.cell + seed);
            let gaps = cut(vec2f(fract(f.x / 0.14) * 0.14, f.y), vec2f(0.035, 0.12), vec2f(0.105, 0.34 * o.size.y - 0.07), k2);
            let solid = select(1.0, mix(0.62, 1.0 - gaps * (1.0 - 0.6 * smoothstep(0.03, 0.12, foot)), near), own > 0.4);
            var c = vec4f(i.col2 * (0.82 + 0.25 * dirt.r) * (1.0 - 0.3 * run * smoothstep(1.1, 0.2, f.y)), r * solid);
            if (h > 0.66) {
                let start = 0.15 + 0.4 * more(h, 7.0);
                let hang = cut(f, vec2f(start, 0.12) * o.size, vec2f(start + 0.17, 0.36) * o.size, k2) * near;
                c = mix(c, vec4f((0.15 + 0.6 * fract(h * vec3f(29.0, 37.0, 53.0))) * (0.8 + 0.25 * sin(f.x * 26.0)), 1.0), hang);
            }
            rail = pack4x8unorm(c);
        }
        s.albedo = mix(s.albedo, inner, hole);
        mask = hole * back;
        f = q;
        lo = vec2f(0.18, 0.05) * o.size;
        hi = vec2f(0.78, 0.72) * o.size;
    } else if (kind == 1u && style != 7u) {
        // Below the sill the rain leaves marks, and the sill itself stands out with a shadow under it.
        let across = smoothstep(lo.x - 0.12, lo.x + 0.1, f.x) * smoothstep(hi.x + 0.12, hi.x - 0.1, f.x);
        s.albedo *= 1.0 - 0.40 * run * across * smoothstep(0.0, 0.1, below) * exp(-max(below, 0.0) * 1.6);
        if (below > 0.25) {
            s.albedo *= 1.0 - G.ground.w * 0.22;
            return s;
        }
        if (below > -0.1) {
            let sill = cut(f, lo - 0.09, vec2f(hi.x + 0.09, lo.y), k2) * near;
            let shaded = cut(f, lo - vec2f(0.09, 0.18), vec2f(hi.x + 0.09, lo.y - 0.09), k2);
            s.albedo = mix(s.albedo * (1.0 - shaded * sunny), mix(s.albedo, vec3f(0.55, 0.52, 0.47), 0.6), sill);
        } else if (own < 0.35 && f.y > hi.y - 0.35) {
            // A hood over the window.
            let hood = cut(f, vec2f(lo.x - 0.15, hi.y + 0.03), vec2f(hi.x + 0.15, hi.y + 0.13), k2) * near;
            let dark = cut(f, vec2f(lo.x - 0.15, hi.y - 0.3), vec2f(hi.x + 0.15, hi.y + 0.03), k2) * (1.0 - cut(f, lo, hi, k2));
            s.albedo = mix(s.albedo * (1.0 - dark * sunny * 0.8), i.col2 * 0.8, hood);
        }
    }
    let hole = cut(f, lo, hi, k2) * mask;
    if (hole > 0.0) {
        let sunk = select(depth, 0.06, balcony) * near;
        let shone = f + (into + sun) * sunk;
        let shade = 1.0 - sunny * (1.0 - cut(shone, lo, hi, k2 / (1.0 + k2 * (0.04 + sunk * 0.1))));
        var q = f + into * sunk;
        let seen = min(cut(q, lo, hi, k2), hole);
        if (seen < 1.0) {
            // The sides of the opening: light sill, dark underneath of the lintel.
            if (q.y > lo.y) { s.albedo *= 1.0 - hole * (0.38 + 0.34 * step(hi.y, q.y)); } else if (kind == 1u) { s.albedo = mix(s.albedo, vec3f(0.55, 0.52, 0.47), 0.6 * hole); }
        }
        let h = hash21(o.cell + vec2f(seed, f32(style) * 7.0));
        let span = hi - lo;
        if (kind == 2u) {
            // A door with two panels and a handle.
            let p = (q - lo) / span;
            let deep = cut(vec2f(p.x, abs(p.y - 0.5)), vec2f(0.16, 0.06), vec2f(0.84, 0.42), k2 * span);
            var c = i.col2 * (0.85 + 0.2 * dirt.r);
            if (style == 1u) { c = mix(vec3f(0.20, 0.10, 0.05), i.col2 * 0.6, step(0.5, own)); }
            c *= 1.0 - 0.22 * deep;
            c = mix(c, vec3f(0.5, 0.42, 0.25), near * step(length((p - vec2f(0.9, 0.46)) * span), 0.045));
            s.albedo = mix(s.albedo, mix(i.col2 * 0.72, c * shade, near), seen);
        } else if (kind == 6u || (kind == 3u && h > 0.90 - 0.42 * step(0.5, night))) {
            // Roller shutters: of the works, and of shops that are closed.
            q = f + into * min(sunk, 0.13);
            let open = select(0.0, step(0.72, h) * (0.35 + 0.5 * more(h, 7.0)), kind == 6u && night < 0.5) * hi.y * near;
            var c = vec3f(0.0);
            if (q.y < open - 0.03) {
                c = room(q, into, o.size, 9.0, h) * 0.10;
            } else {
                let ribs = near * (1.0 - smoothstep(0.03, 0.09, foot));
                c = select(i.col2 * 1.08, mix(vec3f(0.33, 0.34, 0.34), cloth(more(h, 23.0)), 0.55 * step(0.5, more(h, 11.0))), kind == 3u);
                c *= (1.0 + ribs * (0.24 * fract(q.y / 0.11) - 0.12)) * (0.8 + 0.3 * dirt.r) * (1.0 - 0.35 * run);
                c = mix(c, RUST, 0.6 * near * smoothstep(0.62, 0.9, 0.30 + run * 0.35 + dirt.r * 0.45 + 0.14 * exp(-q.y * 2.0)));
                c = mix(c, vec3f(0.03), smoothstep(0.05, 0.0, abs(q.y - open)) * step(0.01, open)) * shade;
            }
            s.albedo = mix(s.albedo, c, seen);
        } else {
            let who = select(h, hash21(vec2f(floor(o.cell.x / 3.0), o.cell.y) + vec2f(seed, 35.0)), kind == 5u);
            var on = 0.0;
            var warm = vec3f(0.0);
            if (night > 0.0) {
                // Behind a wall of glass a room has several panes, lit together. Whole floors stay lit in offices, others are dark.
                var lit = f32((o.sort >> 16u) & 255u) * 0.01;
                warm = mix(vec3f(1.0, 0.72, 0.40), vec3f(0.85, 0.92, 1.0), step(0.78, more(who, 17.0)));
                if (kind >= 4u) { lit *= 0.35 + 1.3 * hash21(vec2f(o.cell.y, seed * 1.3)); warm = mix(warm, vec3f(1.0, 0.90, 0.72), 0.5); }
                on = step(who, lit * night) * night;
            }
            let bars = f32(o.sort >> 24u);
            // Bars between the panes, and a grille before the windows of some houses.
            let b = min(q - lo, hi - q);
            let bar = abs(fract((q.x - lo.x) / span.x * bars + 0.5) - 0.5) * span.x / bars;
            var frames = 1.0 - saturate((min(b.x, b.y) - 0.055) / foot);
            if (bars > 1.0) { frames = max(frames, (1.0 - saturate((bar - 0.02) * k2.x * 2.0)) * step(bar, b.x + 0.01)); }
            if (kind == 1u && span.y > 1.5) { frames = max(frames, 1.0 - saturate((abs(q.y - hi.y + 0.42) - 0.02) * k2.y * 2.0)); }
            if (kind == 1u && style < 3u && own > 0.4 && o.cell.y < 1.5 && !balcony && foot < 0.06) {
                let g2 = abs(fract((f + into * 0.04) / vec2f(0.16, 0.5)) - 0.5) * vec2f(0.16, 0.5);
                let grille = 1.0 - min(saturate((g2.x - 0.008) * k2.x * 2.0), saturate((g2.y - 0.008) * k2.y * 2.0));
                frames = max(frames, grille * (1.0 - smoothstep(0.02, 0.06, foot)) * 0.8);
            }
            frames = mix(far_frames(q - lo, span, kind, k2), frames, near) * seen;
            let glass = seen - frames;
            var c = far_pane(i, kind, h);
            var g = warm * (0.80 + 0.9 * more(who, 31.0) * more(who, 31.0)) * 0.72;
            if (glass > 0.0) {
                var cover = 0.0;
                var stuff = vec3f(0.6);
                let k = more(h, 43.0);
                let deeper = q + into * 0.05;
                let p = (deeper - lo) / span;
                if (kind == 1u) {
                    if (k < 0.55) {
                        // Curtains, drawn back further in some rooms than in others.
                        let gap = select(0.10 + 0.32 * more(h, 61.0), 0.5, k < 0.10);
                        cover = smoothstep(gap + 0.02, gap - 0.02, min(p.x, 1.0 - p.x));
                        stuff = mix(vec3f(0.62, 0.57, 0.46), cloth(more(h, 73.0)), 0.75 * step(0.55, more(h, 83.0))) * (0.72 + 0.28 * sin(deeper.x * 44.0) * (1.0 - smoothstep(0.03, 0.08, foot)));
                    } else if (k < 0.75) {
                        cover = step(0.35 + 0.5 * more(h, 61.0), p.y);
                        stuff = vec3f(0.62, 0.58, 0.48) * (0.85 + 0.15 * step(0.5, fract(deeper.y / 0.07)));
                    }
                } else if (kind >= 4u) {
                    // Blinds hang to different heights.
                    cover = step(select(1.0, 0.25 + 0.75 * more(h, 61.0), k < 0.6), p.y);
                    stuff = vec3f(0.55, 0.56, 0.55) * (0.88 + 0.12 * step(0.5, fract(deeper.y / 0.08)));
                    if (kind == 5u) {
                        cover *= step(0.6, more(h, 67.0));
                        stuff *= i.col * 1.6 + 0.04;
                    }
                }
                // What stands in the room is only worked out where it is seen.
                var inside = vec3f(0.0);
                if (cover < 1.0) {
                    if (kind == 3u) {
                        inside = goods(q, into, o.size, h, foot) * mix(1.9, 1.4, night);
                    } else {
                        inside = room(q, into, o.size, 3.6, h);
                        if (kind == 5u) { inside *= mix(i.col * 3.0, vec3f(1.0), night * 0.7); }
                        if (kind >= 4u && on > 0.0 && into.y > 0.0) {
                            // Lamps run along the ceilings.
                            let up = (o.size.y - 0.4 - q.y) / max(into.y, 1e-3);
                            let x = fract((q.x + into.x * up) / 1.2);
                            inside += vec3f(1.5) * step(up, 7.0) * step(fract(up / 2.2), 0.3) * step(abs(x - 0.5), 0.14) * night;
                        }
                    }
                }
                // By day a room is dark behind its window. A curtain catches the sun.
                c = mix(c, mix(inside * select(0.13, 0.34, kind == 3u), stuff * 0.32 * shade, cover), near * select(1.0, 0.45, kind == 5u));
                g = mix(g, warm * mix(inside * 2.0, stuff * 0.8, cover) * (0.75 + 1.0 * more(who, 31.0)), near);
            }
            if (kind == 5u) {
                let floor_edge = saturate((0.79 - q.y) * k2.y + 0.5);
                c = mix(c, i.col * 0.55, floor_edge);
                g *= 1.0 - floor_edge;
            }
            s.albedo = mix(s.albedo, frame_of(i, kind, own) * shade, seen);
            s.albedo = mix(s.albedo, c, glass);
            s.gloss = max(s.gloss * (1.0 - hole), glass * 0.95);
            s.metal = glass * select(0.05, 0.30, kind == 5u);
            // No two panes stand quite alike, so each mirrors its own piece of sky.
            let tilt = (more(h, 97.0) - 0.5) * select(0.05, 0.09, kind == 5u) * glass;
            s.n = normalize(s.n + vec3f(-s.n.y, s.n.x, 0.5) * tilt);
            s.glow = g * glass * on;
        }
    }
    let before = unpack4x8unorm(rail);
    s.albedo = mix(s.albedo, before.rgb, before.a);
    s.glow *= 1.0 - before.a;
    s.gloss *= 1.0 - before.a;
    s.albedo *= 1.0 - G.ground.w * 0.22 * (1.0 - min(s.gloss, 1.0));
    return s;
}
fn fine_roof(i: VOut, to: vec3f, dist: f32, far: bool) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = i.col;
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let wet = G.ground.w;
    let seed = f32(i.id.y & 1023u);
    let own = hash21(vec2f(seed, 9.1));
    let q = i.q.xy;
    let style = i.id.x;
    let foot = foot_of(dist, dot(to, s.n) / dist);
    let lod = log2(foot);
    let near = select(1.0 - smoothstep(70.0, 120.0, dist), 0.0, far);
    // Pools have their own patterns, and the rest one read far off and a second near by, where it shows.
    var dirt = vec4f(0.5);
    if (style != 19u) { dirt = textureSample(noise_tex, wrap, (i.p.xy + i.p.zz) / 13.0); }
    let steep = length(i.ln.xy);
    // Down the slope, and across it.
    let g = select(vec2f(1.0, 0.0), i.ln.xy / max(steep, 1e-3), steep > 0.03);
    let a = dot(q, g) / max(i.ln.z, 0.3);
    let c = dot(q, vec2f(-g.y, g.x));
    let d = i.dir;
    let across = vec3f(-g.y * d.x - g.x * d.y, -g.y * d.y + g.x * d.x, 0.0);
    let edge = i.size.xy - abs(q);
    let rim = min(edge.x, edge.y);
    var fine = vec4f(0.5, 0.0, 0.5, 0.5);
    if (near > 0.0) {
        if (style == 13u || style == 14u) {
            // Streaks down the slope instead of grain.
            let k = select(vec2f(13.0, 44.0), vec2f(2.4, 9.0), style == 14u);
            fine = mix(fine, textureSampleLevel(grit_tex, wrap, vec2f(c + seed * 5.0, a) / k, lod + log2(512.0 / k.x)), near);
        } else if (style != 9u && style != 11u && style != 19u) {
            fine = mix(fine, grit(q + seed, 3.1, lod), near);
        }
    }
    switch (style) {
        case 9u: {
            // Clay tiles, each a little different, with moss and soot where water stands.
            let row = a / 0.36;
            let at = vec2f(c / 0.27 + 0.5 * fract(floor(row) * 0.5) * 2.0, row);
            let fade = near * (1.0 - smoothstep(0.07, 0.24, foot));
            s.albedo *= 0.86 + 0.3 * dirt.r;
            var tile = 0.80;
            if (fade > 0.0) {
                let one = hash21(floor(at) + seed);
                s.n = normalize(s.n + across * cos(at.x * 6.2832) * 0.34 * fade);
                tile = mix(tile, (0.72 + 0.34 * one) * (0.5 + 0.5 * smoothstep(0.0, 0.22, fract(at.y))), fade);
            }
            s.albedo *= tile;
            let old = smoothstep(0.46, 0.80, dirt.g * 0.6 + dirt.b * 0.4 + (own - 0.5) * 0.3);
            s.albedo = mix(s.albedo, s.albedo * vec3f(0.42, 0.45, 0.38) + 0.008, old * 0.65);
            // The ridge is capped.
            let cap = 1.0 - smoothstep(0.16, 0.18 + foot, abs(a));
            s.albedo = mix(s.albedo, i.col * 1.10 * (0.8 + 0.25 * step(0.08, fract(c / 0.45))), cap * step(0.03, steep));
        }
        case 13u: {
            // Ribbed sheets that overlap, bleach and rust.
            let rib = near * (1.0 - smoothstep(0.05, 0.16, foot));
            if (rib > 0.0) { s.n = normalize(s.n + across * cos(c * 31.0) * 0.42 * rib); }
            let seams = near * (1.0 - smoothstep(0.15, 0.5, foot));
            s.albedo *= 0.86 + 0.22 * (dirt.g - 0.3);
            var bolts = 0.0;
            if (seams > 0.0) {
                let sheet = vec2f(c / 0.86, (a + 40.0) / 2.9);
                let one = hash21(floor(sheet) + seed) - 0.5;
                let lap = 1.0 - smoothstep(0.0, 0.05 + foot, fract(sheet.y) * 2.9);
                let joint = 1.0 - smoothstep(0.0, 0.03 + foot, fract(sheet.x) * 0.86);
                s.albedo *= 1.0 + (one * 0.16 - lap * 0.28 - joint * 0.14) * seams;
                bolts = (max(1.0 - fract(sheet.y) * 3.0, 0.0) + one) * 0.10 * seams;
            }
            let bright = max(i.col.r, max(i.col.g, i.col.b));
            let age = own * own * (1.0 - 0.7 * smoothstep(0.35, 0.7, bright));
            let run = fine.b;
            let rust = smoothstep(0.76 - age * 0.34, 1.06 - age * 0.30, dirt.b * 0.55 + run * 0.45 + bolts);
            s.albedo = mix(s.albedo, mix(vec3f(0.23, 0.105, 0.05), vec3f(0.11, 0.055, 0.035), run) * (0.8 + 0.4 * fine.r), rust * 0.85);
            s.gloss = 0.22 * (1.0 - rust);
        }
        case 14u: {
            // Thatch in layers, combed down the slope.
            let layer = fract(a / 0.75 + dirt.g * 0.5);
            let fade = near * (1.0 - smoothstep(0.12, 0.5, foot));
            s.albedo *= (0.62 + 0.3 * dirt.r + 0.55 * (fine.b - 0.4)) * (1.0 - 0.32 * fade * smoothstep(0.75, 1.0, layer));
        }
        case 12u: {
            let h = i.size.xy;
            let turf = fine.a * 0.6 + fine.r * 0.4;
            s.albedo = mix(s.albedo, vec3f(dot(s.albedo, vec3f(0.3, 0.55, 0.15))) * vec3f(1.05, 1.0, 0.45), 0.30);
            s.albedo *= (0.9 + 0.2 * step(0.5, fract(q.y / 9.0))) * (0.72 + 0.4 * turf + 0.3 * (dirt.r - 0.5));
            // Worn to the soil before the goals and in the middle.
            let worn = max(1.0 - length((abs(q) - vec2f(0.0, h.y * 0.82)) * vec2f(0.8, 1.0)) / 5.0, 0.7 - length(q) / 6.0) + dirt.g - 0.5;
            s.albedo = mix(s.albedo, vec3f(0.30, 0.17, 0.09) * (0.8 + 0.4 * fine.r), smoothstep(0.2, 0.65, worn) * 0.75);
            let e = abs(abs(q) - h * 0.9);
            let line = min(min(e.x + step(h.y * 0.9, abs(q.y)) * 9.0, e.y + step(h.x * 0.9, abs(q.x)) * 9.0), min(abs(q.y), abs(length(q) - 7.0)));
            s.albedo = mix(i.col2 * (0.8 + 0.2 * turf), s.albedo, smoothstep(0.1, 0.22 + foot * 2.0, line));
        }
        case 11u: {
            let r = step(0.35, fract(q.x * 1.1)) * 0.35;
            let fade = 1.0 - smoothstep(0.1, 0.3, foot);
            let seat = smoothstep(0.05, 0.12, abs(fract(q.y / 0.55) - 0.5));
            s.albedo = mix(i.col2, i.col, r) * (0.8 + 0.3 * dirt.r) * (1.0 - 0.3 * seat * fade * step(0.35, fract(q.x * 1.1)));
        }
        case 8u: { s.albedo *= (0.85 + dirt.r * 0.25) * (0.9 + 0.2 * fine.r); }
        case 15u: {
            // Slabs with sand blown over them.
            let k = abs(fract(q / 2.4) - 0.5) * 2.4;
            // Heaps of sand and stone use the same number, without the joints.
            let laid = step(steep, 0.03);
            let joint = smoothstep(1.2 - 0.02 - foot, 1.2, max(k.x, k.y)) * (1.0 - smoothstep(0.15, 0.5, foot)) * laid;
            s.albedo *= 1.0 + (1.0 - laid) * (fine.r + fine.a - 1.0) * 0.5;
            s.albedo *= (0.78 + dirt.r * 0.35) * (1.0 + (hash21(floor(q / 2.4) + seed) - 0.5) * 0.10 * laid - joint * 0.22 + (fine.r - 0.5) * 0.25 - fine.g * 0.2);
            s.albedo = mix(s.albedo, vec3f(0.40, 0.25, 0.15), 0.35 * laid * smoothstep(0.52, 0.75, dirt.g));
        }
        case 16u: {
            // Marked bays, with oil where the engines stand.
            let row = abs(abs(q.x) / i.size.x - 0.46);
            let k = (q.y + i.size.y - 0.6) / 2.6;
            let bay = abs(fract(k) - 0.5) * 2.6;
            s.albedo *= (0.78 + dirt.r * 0.35) * (1.0 + (fine.r - 0.5) * 0.45 - fine.g * 0.35);
            s.albedo = mix(s.albedo, vec3f(0.33, 0.22, 0.14), 0.22 * dirt.g);
            let oil = smoothstep(0.42, 0.0, length(vec2f(abs(row - 0.28) * i.size.x - 1.2, 1.3 - bay)) - dirt.b * 0.5) * step(0.45, hash21(vec2f(floor(k), sign(q.x) + step(0.46, abs(q.x) / i.size.x)) + seed));
            s.albedo *= 1.0 - 0.6 * oil;
            let line = (1.0 - smoothstep(0.05, 0.05 + foot * 2.0, 1.3 - bay)) * step(0.1, row) * step(row, 0.45);
            s.albedo = mix(s.albedo, i.col2, line * 0.8 * (0.65 + 0.35 * smoothstep(0.3, 0.6, fine.r)));
        }
        case 17u: {
            let walk = min(min(abs(q.x), abs(q.y)), abs(length(q) - 9.0) + 0.35);
            let path = max(1.0 - smoothstep(1.2, 1.35 + foot, walk + (fine.a - 0.5) * 0.3), 1.0 - smoothstep(1.0, 1.15 + foot, rim + (fine.a - 0.5) * 0.3));
            let turf = i.col * vec3f(1.14, 0.92, 1.15) * (0.62 + dirt.r * 0.45 + fine.a * 0.42 + (fine.r - 0.5) * 0.3);
            let dry = mix(turf, vec3f(0.36, 0.27, 0.10) * (0.7 + 0.5 * fine.r), 0.75 * smoothstep(0.42, 0.68, dirt.b * 0.6 + dirt.a * 0.4));
            s.albedo = mix(dry, i.col2 * (0.82 + dirt.g * 0.3) * (0.85 + 0.3 * fine.r), path);
        }
        case 18u: {
            // Rows of plants, leaf by leaf near by.
            let fade = 1.0 - smoothstep(0.25, 0.9, foot);
            let row = smoothstep(0.1, 0.75, sin(q.x * 4.4 + dirt.g * 1.2 + (fine.a - 0.5) * 1.6) * 0.5 + 0.5);
            let grown = (0.55 + 0.6 * dirt.r) * (0.55 + 0.9 * fine.a);
            s.albedo = mix(i.col * (0.8 + 0.4 * fine.r), i.col2 * grown, mix(0.62, row, fade));
            s.albedo = mix(s.albedo, s.albedo * vec3f(1.5, 1.25, 0.7), 0.5 * smoothstep(0.55, 0.8, dirt.b));
        }
        case 19u: {
            // Pool water over tiles, with light playing on the floor.
            let t = G.cam.w;
            let r1 = broad(q + vec2f(t * 0.18, t * 0.12), 6.0, lod).rg;
            let r2 = broad(q.yx - vec2f(t * 0.11, -t * 0.13), 4.3, lod).gb;
            let k = abs(fract((q + (r1 - 0.5) * 0.35) / 0.6) - 0.5) * 0.6;
            let joint = smoothstep(0.27 - foot, 0.3, max(k.x, k.y)) * (1.0 - smoothstep(0.06, 0.2, foot));
            let play = 1.0 - abs(r1.x + r2.x - 1.0) * 5.0;
            s.albedo *= (0.85 + 0.45 * max(play, 0.0) * max(play, 0.0)) * (1.0 - 0.18 * joint);
            s.n = normalize(s.n + vec3f((r1 - 0.5) + (r2 - 0.5), 0.0) * 0.10);
            s.gloss = 0.85;
        }
        case 20u: {
            let p = vec2f(q.x, abs(q.y) - i.size.y * 0.5);
            let h = vec2f(i.size.x * 0.72, i.size.y * 0.4);
            let e = abs(abs(p) - h);
            let inside = step(abs(p.x), h.x + 0.1) * step(abs(p.y), h.y + 0.1);
            let line = min(min(e.x, e.y), min(abs(p.x) + step(h.y * 0.55, abs(p.y)) * 9.0, abs(abs(p.y) - h.y * 0.55)));
            s.albedo = mix(i.col2, s.albedo * (0.84 + dirt.r * 0.24 + (fine.r - 0.5) * 0.16), max(smoothstep(0.05, 0.12 + foot * 2.0, line), 1.0 - inside));
            s.gloss = 0.1;
            // Dark blue ones are solar panels: glass over cells, in frames.
            if (i.col.b > i.col.r * 2.2 && i.col.b < 0.1) {
                let k = q / vec2f(1.65, 1.0);
                let g = abs(fract(k) - 0.5);
                let gap = max(smoothstep(0.5 - 0.02 - foot / 1.65, 0.5, g.x), smoothstep(0.5 - 0.03 - foot, 0.5, g.y));
                let small = max(smoothstep(0.42, 0.5, abs(fract(k.x * 10.0) - 0.5)), smoothstep(0.42, 0.5, abs(fract(k.y * 6.0) - 0.5))) * (1.0 - smoothstep(0.02, 0.07, foot));
                s.albedo = mix(vec3f(0.010, 0.020, 0.052) * (0.8 + 0.5 * hash21(floor(k) + seed)), vec3f(0.05, 0.07, 0.11), small);
                s.albedo = mix(s.albedo, vec3f(0.36, 0.38, 0.40), gap * (1.0 - 0.7 * smoothstep(0.1, 0.5, foot)));
                s.gloss = 0.9 * (1.0 - gap);
            }
        }
        default: {
            // Flat roofs: felt laid in strips, bare screed, or silver paint, by building.
            let pond = dirt.b * 0.6 + dirt.g * 0.4;
            let strip = c / 1.05;
            let seams = near * (1.0 - smoothstep(0.10, 0.45, foot));
            var joint = 0.0;
            var one = 0.0;
            if (seams > 0.0 && (own < 0.45 || own >= 0.72)) {
                one = hash21(vec2f(floor(strip), seed));
                let cross = (a + 7.0 * one) / 7.5;
                joint = max(1.0 - smoothstep(0.03, 0.05 + foot, fract(strip) * 1.05), 1.0 - smoothstep(0.03, 0.05 + foot, fract(cross) * 7.5)) * seams;
                one = (more(one + floor(cross) * 0.381, 7.7) - 0.5) * seams;
            }
            var b = vec3f(0.24, 0.23, 0.22);
            if (own < 0.45) {
                b = vec3f(0.105, 0.104, 0.108) * (1.0 + 0.24 * one) * (1.0 - 0.4 * joint);
                b = mix(b, vec3f(0.17, 0.165, 0.16), smoothstep(0.48, 0.7, dirt.r) * 0.6);
            } else if (own < 0.72) {
                b = mix(vec3f(0.27, 0.255, 0.235), i.col, 0.25) * (1.0 - 0.3 * fine.g);
            } else {
                b = vec3f(0.44, 0.45, 0.45) * (1.0 - 0.18 * joint);
                b = mix(b, vec3f(0.20), 0.55 * smoothstep(0.45, 0.80, dirt.r));
                s.gloss = 0.15;
            }
            s.albedo = b * (0.74 + dirt.r * 0.42) * (0.88 + 0.24 * fine.r);
            // Dust settles along the edges and where the last puddle dried, which leaves a pale rim.
            s.albedo = mix(s.albedo, vec3f(0.36, 0.23, 0.14), 0.42 * exp(-max(rim, 0.0) * 1.3) * (0.4 + dirt.g) + 0.10 * smoothstep(0.45, 0.70, pond));
            s.albedo *= 1.0 + 0.25 * (1.0 - smoothstep(0.0, 0.02 + foot * 0.1, abs(pond - 0.5))) * near;
            s.gloss = max(s.gloss, wet * 0.75 * smoothstep(0.50, 0.56, pond));
        }
    }
    s.albedo *= 1.0 - wet * 0.3;
    s.gloss = max(s.gloss, wet * 0.3);
    return s;
}
// Overlays read best on a paler, greyer city.
fn paled(c: vec3f) -> vec3f { return mix(c, vec3f(dot(c, vec3f(0.3, 0.55, 0.15)) * 0.6 + 0.12), G.misc.x * 0.75); }
// `fs` near the camera and without the fine parts, `fs_far` for pieces of the map far away.
@fragment fn fs(i: VOut) -> @location(0) vec4f {
    var s: Surf;
    if (G.fine.x < 0.5) {
        s = plain_front(i);
        if (G.misc.x > 0.0) { s.albedo = paled(s.albedo); }
        return vec4f(light(i.p, s), 1.0);
    }
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    if (i.ln.z > 0.35) { s = fine_roof(i, to, dist, false); } else { s = fine_front(i, to, dist, false); }
    if (G.misc.x > 0.0) { s.albedo = paled(s.albedo); }
    return vec4f(light_fine(to, dist, s), 1.0);
}
@fragment fn fs_far(i: VOut) -> @location(0) vec4f {
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    var s: Surf;
    if (i.ln.z > 0.35) { s = fine_roof(i, to, dist, true); } else { s = fine_front(i, to, dist, true); }
    if (G.misc.x > 0.0) { s.albedo = paled(s.albedo); }
    return vec4f(light_fine(to, dist, s), 1.0);
}
