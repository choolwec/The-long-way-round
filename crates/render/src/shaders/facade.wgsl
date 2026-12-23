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
// Many different numbers from one, 0 to 1.
fn more(h: f32, k: f32) -> f32 { return fract(h * k); }
// Cloth, crates and goods: strong colours, a little faded.
fn cloth(h: f32) -> vec3f {
    let c = 0.5 + 0.5 * cos(6.2832 * (h + vec3f(0.02, 0.36, 0.62)));
    return mix(vec3f(0.52, 0.44, 0.33), c * c, 0.25 + 0.4 * fract(h * 5.3));
}
// The room behind a pane, as a box seen through it. q: metres in the cell; d: metres sideways for each metre in.
fn room(q: vec2f, d: vec2f, size: vec2f, deep: f32, h: f32) -> vec3f {
    let gone = select(size - q, q, d < vec2f(0.0)) / max(abs(d), vec2f(1e-3));
    let t = max(min(deep, min(gone.x, gone.y)), 0.0);
    let at = q + d * t;
    let wall = mix(vec3f(0.72, 0.64, 0.5), cloth(more(h, 13.0)), 0.35);
    var c = wall * 0.7;
    if (t == gone.y) {
        c = select(vec3f(0.75), vec3f(0.23, 0.15, 0.10), d.y < 0.0);
    } else if (t == deep) {
        // Something dark stands against the far wall, and a picture hangs over it.
        let x = at.x / size.x - 0.2 - 0.5 * more(h, 29.0);
        c = wall;
        if (abs(x) < 0.17 && at.y < 0.9 + more(h, 41.0)) { c = vec3f(0.16, 0.09, 0.05); }
        if (abs(x + 0.33) < 0.07 && abs(at.y - 1.7) < 0.25) { c = cloth(more(h, 53.0)); }
    }
    return c * exp(-t * 0.22);
}
// Crates, bolts of cloth and tins on shelves, a pace or two behind a shop window.
fn goods(q: vec2f, d: vec2f, size: vec2f, h: f32, foot: f32) -> vec3f {
    var c = room(q, d, size, 4.5, h);
    for (var k = 0; k < 2; k++) {
        let deep = 1.9 - f32(k) * 1.2;
        let at = q + d * deep;
        let rows = select(vec2f(0.34, 0.52), vec2f(0.46, 0.40), k == 1);
        let g = at / rows;
        let id = floor(g);
        let e = hash21(id + vec2f(h * 91.0, f32(k) * 7.0));
        let tall = select(4.0, 2.0, k == 1);
        // Goods of one kind lie together.
        let kind = hash21(vec2f(floor(id.x / 3.0) + h * 57.0, id.y + f32(k) * 9.0));
        let f = fract(g);
        let there = step(f.y, 0.35 + e * 0.5) * step(abs(f.x - 0.5), 0.34 + 0.13 * more(e, 7.0)) * step(id.y, tall - 1.0 - step(0.6, kind)) * step(0.2, e) * step(0.0, at.x) * step(at.x, size.x);
        let shelf = step(0.94, f.y) * step(id.y, tall - 1.0) * f32(k == 0);
        let soft = 1.0 - smoothstep(0.10, 0.35, foot);
        c = mix(c, vec3f(0.33, 0.24, 0.16), shelf * soft);
        c = mix(c, cloth(kind) * (0.65 + 0.5 * f.y) * (0.75 + 0.5 * more(e, 19.0)), max(there * soft, (1.0 - soft) * 0.45 * step(at.y, rows.y * tall)));
    }
    return c;
}
fn fine_front(i: VOut) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let night = G.sun_col.w;
    let wet = G.ground.w;
    let style = i.id.x;
    let seed = f32(i.id.y & 1023u);
    let own = hash21(vec2f(seed, 3.7));   // one number for the whole building
    let along = abs(i.ln.x) < abs(i.ln.y);
    let wide = 2.0 * select(i.size.y, i.size.x, along);
    let u = select(i.q.y, i.q.x, along) + wide * 0.5;
    let z = i.q.z;
    let tall = i.size.z;
    let ground = z - 0.4;
    let front = i.ln.x > 0.7;
    let w = max(vec2f(fwidth(u), fwidth(z)), vec2f(1e-4));
    let foot = max(w.x, w.y);
    let to = G.cam.xyz - i.p;
    let dist = length(to);
    let near = 1.0 - smoothstep(70.0, 130.0, dist);
    // The view and the sun in the building's own directions.
    let d = i.dir;
    let v = vec3f(dot(to.xy, d), to.y * d.x - to.x * d.y, to.z) / dist;
    let l = vec3f(dot(G.sun.xy, d), G.sun.y * d.x - G.sun.x * d.y, G.sun.z);
    let e = select(vec3f(0.0, 1.0, 0.0), vec3f(1.0, 0.0, 0.0), along);
    let side = vec3f(e.x * d.x - e.y * d.y, e.x * d.y + e.y * d.x, 0.0);
    let vn = dot(v, i.ln);
    let ln = dot(l, i.ln);
    let into = -vec2f(dot(v, e) - vn * dot(i.ln, e), v.z) / max(vn, 0.14);
    let sun = vec2f(dot(l, e) - ln * dot(i.ln, e), l.z) / max(ln, 0.14);
    let sunny = 0.62 * smoothstep(0.0, 0.12, ln) * min(G.sun.w * 0.5, 1.0);

    // Plaster: never one flat colour, red dust at the foot, dark runs from the top and below the sills.
    let dirt = textureSample(noise_tex, wrap, (vec2f(u, z) + seed * 3.1) / 17.0);
    let mid = 1.0 - smoothstep(350.0, 520.0, dist);
    var runs = 0.5;
    if (mid > 0.0) {
        runs = mix(0.5, textureSampleLevel(grit_tex, wrap, vec2f(u / 11.0 + seed * 0.37, z / 38.0), log2(max(w.x * 512.0 / 11.0, w.y * 512.0 / 38.0))).b, mid);
    }
    // The end of a tiled gable is wall, not roof.
    s.albedo = select(i.col, i.col2, style == 9u) * (0.80 + 0.30 * dirt.r);
    s.albedo = mix(s.albedo, s.albedo * vec3f(0.90, 0.88, 0.80), smoothstep(0.40, 0.70, dirt.b));
    let dusty = exp(-max(ground, 0.0) * (1.1 + dirt.g * 1.6)) * (0.35 + 0.45 * dirt.b) * select(1.0, select(0.0, 0.5, style == 8u), style == 9u || style == 8u);
    s.albedo = mix(s.albedo, vec3f(0.33, 0.175, 0.095), dusty * 0.62);
    let run = smoothstep(0.42, 0.85, runs);
    s.albedo *= 1.0 - 0.38 * run * exp(-max(tall - z, 0.0) * 0.55);
    var skin = 1.0;
    if (near > 0.0) {
        let g = grit(vec2f(u + seed, z), 2.7, foot);
        skin = 1.0 + ((g.r - 0.5) * 0.30 - g.g * 0.16) * near;
    }

    var kind = 0;                 // 1 window, 2 door, 3 shop window, 4 office band, 5 glass wall, 6 roller door, 7 plain opening
    var f = vec2f(0.0);           // metres in the cell
    var size = vec2f(3.0);
    var lo = vec2f(0.0);
    var hi = vec2f(0.0);
    var cell = vec2f(0.0);
    var sunk = 0.14;               // how far the pane lies back
    var lit = 0.45;
    var bars = 1.0;               // panes side by side
    var mask = 1.0;
    var rail = vec4f(0.0);        // drawn last, before everything
    let wood = select(select(vec3f(0.62), vec3f(0.055, 0.05, 0.045), own > 0.45), vec3f(0.17, 0.085, 0.04), own > 0.75);
    var frame = wood;
    switch (style) {
        case 0u: {
            let n = max(floor(wide / 3.2), 1.0);
            size = vec2f(wide / n, 2.4);
            cell = vec2f(floor(u / size.x), 0.0);
            f = vec2f(u - cell.x * size.x, ground);
            if (own > 0.42) {
                // Blocks laid in courses.
                let row = floor(z / 0.21);
                let b = vec2f(u / 0.42 + 0.5 * fract(row * 0.5) * 2.0, z / 0.21);
                let g = abs(fract(b) - 0.5) * vec2f(0.42, 0.21);
                let joint = max(smoothstep(0.21 - 0.014 - w.x, 0.21, g.x), smoothstep(0.105 - 0.012 - w.y, 0.105, g.y));
                let fade = 1.0 - smoothstep(0.03, 0.10, foot);
                s.albedo *= 1.0 + fade * ((hash21(floor(b) + seed) - 0.5) * 0.16 - joint * 0.28);
            } else {
                let r = 1.0 - smoothstep(0.03, 0.10, w.x);
                s.n = normalize(s.n + side * cos(u * 42.0) * 0.45 * r);
                s.albedo = mix(s.albedo, vec3f(0.23, 0.10, 0.045), 0.65 * smoothstep(0.55, 0.8, runs * 0.55 + dirt.g * 0.45 + 0.12 * exp(-ground)));
            }
            if (front && cell.x < 0.5) {
                kind = 2; lo = vec2f(0.3, 0.0) * size; hi = vec2f(0.62, 0.84) * size; sunk = 0.07;
            } else {
                kind = 1; lo = vec2f(0.34, 0.42) * size; hi = vec2f(0.66, 0.78) * size; sunk = 0.1; bars = 2.0;
            }
            lit = 0.35;
        }
        case 1u: {
            let n = max(floor(wide / 3.4), 1.0);
            size = vec2f(wide / n, 3.0);
            cell = floor(vec2f(u, ground) / size);
            f = vec2f(u, ground) - cell * size;
            if (front && cell.y < 0.5 && cell.x == floor(n * 0.5)) {
                kind = 2; lo = vec2f(0.33, 0.0) * size; hi = vec2f(0.64, 0.72) * size;
            } else {
                kind = 1; lo = vec2f(0.21, 0.30) * size; hi = vec2f(0.79, 0.74) * size; bars = 3.0;
            }
            lit = 0.55;
        }
        case 2u: {
            let n = max(floor(wide / 3.6), 1.0);
            size = vec2f(wide / n, 3.0);
            cell = floor(vec2f(u, ground) / size);
            f = vec2f(u, ground) - cell * size;
            // The edge of each floor shows as a line, with a shadow under it.
            s.albedo *= 1.0 - 0.22 * pane(f, vec2f(-9.0, -0.09), vec2f(99.0, 0.06), w);
            kind = 1; lo = vec2f(0.25, 0.32) * size; hi = vec2f(0.78, 0.78) * size; bars = 2.0;
            if (abs(i.ln.x) > 0.7 && (u32(cell.x) & 1u) == 0u && z - f.y + 2.7 < tall) {
                // A balcony sunk into the wall: its back wall holds the window.
                let a = vec2f(0.06, 0.03) * size;
                let b = vec2f(0.94, 0.90) * size;
                let deep = 1.15;
                let q = f + into * deep;
                let hole = pane(f, a, b, w);
                let back = pane(q, a, b, w);
                let shone = pane(q + sun * deep, a, b, w + 0.04);
                let up = step(q.y, a.y);
                let near_top = smoothstep(b.y - 1.4, b.y, q.y);
                let inner = s.albedo * mix(select(vec3f(0.55), vec3f(0.9), up > 0.5) * (1.0 - 0.45 * step(b.y, q.y)), vec3f(0.80 - 0.25 * near_top), back) * (1.0 - sunny * (1.0 - shone));
                // The rail in front, solid or of bars, with washing over some.
                let r = pane(f, vec2f(0.04, 0.0) * size, vec2f(0.96, 0.34) * size, w);
                let h = hash21(cell + seed);
                let gaps = pane(vec2f(fract(f.x / 0.14) * 0.14, f.y), vec2f(0.035, 0.12), vec2f(0.105, 0.34 * size.y - 0.07), w);
                let solid = select(1.0, 1.0 - gaps * (1.0 - 0.6 * smoothstep(0.03, 0.12, w.x)), own > 0.4);
                rail = vec4f(i.col2 * (0.85 + 0.25 * dirt.r) * (1.0 - 0.3 * run * smoothstep(1.1, 0.2, f.y)), r * solid);
                let hang = pane(f, vec2f(0.15 + 0.4 * more(h, 7.0), 0.12) * size, vec2f(0.30 + 0.45 * more(h, 7.0), 0.36) * size, w) * step(0.66, h);
                rail = mix(rail, vec4f(cloth(hash21(cell.yx + seed)) * (0.8 + 0.25 * sin(f.x * 26.0)), 1.0), hang);
                s.albedo = mix(s.albedo, inner, hole);
                mask = hole * back;
                f = q;
                lo = vec2f(0.18, 0.05) * size; hi = vec2f(0.78, 0.72) * size;
                sunk = 0.06;
            }
            lit = 0.6;
        }
        case 3u: {
            if (ground < 3.5) {
                let n = max(floor(wide / 4.6), 1.0);
                size = vec2f(wide / n, 3.5);
                cell = vec2f(floor(u / size.x), 99.0);
                f = vec2f(u - cell.x * size.x, ground);
                s.albedo = mix(s.albedo, i.col2 * (0.85 + 0.25 * dirt.r), 0.35);
                // Each shop paints its own piece of wall.
                let paint = mix(i.col2, cloth(hash21(cell + seed * 1.7)), 0.6);
                let plinth = pane(f, vec2f(0.12, -1.0), vec2f(size.x - 0.12, 0.95), w) * step(own, 0.75);
                if (!front && abs(i.ln.y) <= 0.7) {
                    // Round the back: a barred window high up, and a door to the yard.
                    if (cell.x == 1.0) {
                        kind = 2; lo = vec2f(1.2, 0.0); hi = vec2f(2.3, 2.2);
                    } else if ((u32(cell.x) + i.id.y) % 2u == 0u) {
                        kind = 1; lo = vec2f(0.32, 0.52) * size; hi = vec2f(0.62, 0.74) * size; bars = 2.0;
                        cell.y = 0.0;
                    }
                }
                if (front || abs(i.ln.y) > 0.7) {
                    s.albedo = mix(s.albedo, paint * (0.8 + 0.3 * dirt.r) * (1.0 - dusty * 0.5), 0.6 * plinth);
                    kind = 3; lo = vec2f(0.06, 0.1) * size; hi = vec2f(0.94, 0.78) * size; sunk = 0.22; bars = 4.0;
                    if (abs(i.ln.y) > 0.7 && (u32(cell.x) + i.id.y) % 3u == 0u) { kind = 0; }
                }
                lit = 0.8;
            } else {
                let n = max(floor(wide / 3.0), 1.0);
                size = vec2f(wide / n, 3.1);
                cell = floor(vec2f(u, ground - 3.5) / size);
                f = vec2f(u, ground - 3.5) - cell * size;
                kind = 1; lo = vec2f(0.22, 0.28) * size; hi = vec2f(0.78, 0.8) * size; bars = 2.0;
                s.albedo = mix(s.albedo, i.col2 * 0.9, 0.6 * pane(f, vec2f(0.17, 0.18) * size, vec2f(0.83, 0.25) * size, w));
                lit = 0.35;
            }
        }
        case 4u: {
            let n = max(floor(wide / 2.4), 1.0);
            size = vec2f(wide / n, 3.4);
            cell = floor(vec2f(u, ground) / size);
            f = vec2f(u, ground) - cell * size;
            kind = 4; lo = vec2f(0.1, 0.26) * size; hi = vec2f(0.9, 0.84) * size; bars = 2.0; sunk = 0.3;
            s.albedo = mix(s.albedo, i.col2, 0.5 * pane(f, vec2f(-9.0, 0.88 * size.y), vec2f(99.0, 0.97 * size.y), w));
            // Piers stand a little darker at their joints with the bands.
            cell.x = floor(cell.x * 0.5);
            frame = vec3f(0.07);
            lit = 0.3;
        }
        case 5u: {
            let n = max(floor(wide / 1.6), 1.0);
            size = vec2f(wide / n, 3.6);
            cell = floor(vec2f(u, z) / size);
            f = vec2f(u, z) - cell * size;
            kind = 5; lo = vec2f(0.05, 0.05) * size; hi = vec2f(0.95, 0.97) * size; bars = 1.0; sunk = 0.1;
            lit = 0.3;
        }
        case 6u: {
            let r = 1.0 - smoothstep(0.05, 0.16, w.x);
            s.n = normalize(s.n + side * cos(u * 25.0) * 0.5 * r);
            s.gloss = 0.08;
            let band = pane(vec2f(0.5, z), vec2f(-1.0, 0.8 * tall), vec2f(2.0, 0.9 * tall), vec2f(1.0, w.y));
            s.albedo = mix(s.albedo, i.col2 * (0.85 + 0.25 * dirt.r), band * 0.8);
            // Sheets overlap, and rust creeps up from the ground and down from the bolts.
            let sheet = hash21(vec2f(floor(u / 0.9), floor(z / 3.1) + seed));
            let lap = 1.0 - smoothstep(0.0, 0.03 + w.y, abs(fract(z / 3.1) - 0.02) * 3.1);
            s.albedo *= 1.0 + (sheet - 0.5) * 0.12 - lap * 0.2;
            s.albedo = mix(s.albedo, vec3f(0.24, 0.105, 0.045), 0.6 * smoothstep(0.62, 0.86, runs * 0.6 + dirt.g * 0.4 + 0.16 * exp(-ground * 1.5) + 0.1 * exp(-fract(z / 3.1) * 6.0)));
            if (front && ground < 4.6) {
                let n = max(floor(wide / 9.0), 1.0);
                size = vec2f(wide / n, 4.6);
                cell = vec2f(floor(u / size.x), 77.0);
                f = vec2f(u - cell.x * size.x, ground);
                kind = 6; lo = vec2f(0.25, 0.0) * size; hi = vec2f(0.75, 0.95) * size; sunk = 0.28;
            } else if (tall > 6.0 && z > 0.6 * tall) {
                size = vec2f(3.0, tall);
                cell = vec2f(floor(u / 3.0), 7.0);
                f = vec2f(u - cell.x * 3.0, z);
                kind = 4; lo = vec2f(0.3, 0.64 * tall); hi = vec2f(2.7, 0.74 * tall); sunk = 0.08; bars = 4.0;
                frame = vec3f(0.3);
            }
            lit = 0.6;
        }
        case 7u: {
            let n = max(floor(wide / 3.8), 1.0);
            size = vec2f(wide / n, 3.0);
            cell = floor(vec2f(u, ground) / size);
            f = vec2f(u, ground) - cell * size;
            let post = 1.0 - pane(f, vec2f(0.05 * size.x, -9.0), vec2f(0.95 * size.x, 99.0), w);
            s.albedo = mix(s.albedo, i.col2, post);
            kind = 1; lo = vec2f(0.2, 0.08) * size; hi = vec2f(0.8, 0.74) * size; sunk = 0.5; bars = 3.0;
            frame = vec3f(0.17, 0.085, 0.04);
            lit = 0.7;
        }
        case 10u: {
            // Building site: you look right into the open floors.
            size = vec2f(4.0, 3.2);
            cell = floor(vec2f(u, z) / size);
            f = vec2f(u, z) - cell * size;
            let open = pane(f, vec2f(0.08, 0.1) * size, vec2f(0.92, 1.1) * size, w);
            let r = dot(room(f, into, vec2f(4.0, 3.1), 7.0, 0.3), vec3f(0.33));
            s.albedo = mix(s.albedo, vec3f(0.26, 0.24, 0.21) * (0.25 + r), open);
            let net = step(0.6, hash21(vec2f(cell.x, cell.y + seed)));
            s.albedo = mix(s.albedo, vec3f(0.08, 0.22, 0.12) * (0.8 + 0.3 * sin(u * 5.0 + dirt.r * 6.0)), net * open * 0.85);
        }
        case 13u: {
            let r = 1.0 - smoothstep(0.04, 0.14, w.x);
            s.n = normalize(s.n + side * cos(u * 22.0) * 0.55 * r);
            s.albedo *= 1.0 + 0.05 * sin(u * 22.0) * r;
            s.albedo = mix(s.albedo, vec3f(0.24, 0.105, 0.045), 0.6 * smoothstep(0.66, 0.88, runs * 0.6 + dirt.g * 0.4 + 0.1 * exp(-z * 2.0)));
        }
        default: {}
    }
    // A window that the top of the wall would cut off is left out.
    if ((kind == 1 || kind == 4) && style != 6u && z - f.y + hi.y > tall - 0.1 && mask == 1.0) { kind = 0; }
    if (kind != 0) {
        let hole = pane(f, lo, hi, w) * mask;
        let h = hash21(cell + vec2f(seed, f32(style) * 7.0));
        // Below the sill the rain leaves marks, and the sill itself stands out with a shadow under it.
        if (kind == 1 && style != 7u) {
            let below = lo.y - f.y;
            let across = smoothstep(lo.x - 0.12, lo.x + 0.1, f.x) * smoothstep(hi.x + 0.12, hi.x - 0.1, f.x);
            s.albedo *= 1.0 - 0.40 * run * across * smoothstep(0.0, 0.1, below) * exp(-max(below, 0.0) * 1.6);
            let sill = pane(f, lo - vec2f(0.09, 0.09), vec2f(hi.x + 0.09, lo.y), w);
            let shaded = pane(f, lo - vec2f(0.09, 0.09 + 0.09), vec2f(hi.x + 0.09, lo.y - 0.09), w);
            s.albedo = mix(s.albedo * (1.0 - shaded * sunny * mask), mix(s.albedo, vec3f(0.55, 0.52, 0.47), 0.6), sill * mask);
            if (own < 0.35) {
                // A hood over the window.
                let hood = pane(f, vec2f(lo.x - 0.15, hi.y + 0.03), vec2f(hi.x + 0.15, hi.y + 0.13), w);
                let dark = pane(f, vec2f(lo.x - 0.15, hi.y - 0.3), vec2f(hi.x + 0.15, hi.y + 0.03), w) * (1.0 - hole);
                s.albedo = mix(s.albedo * (1.0 - dark * sunny * 0.8), i.col2 * 0.8, hood * mask);
            }
        }
        s.albedo *= skin;
        var q = f + into * sunk;
        let seen = pane(q, lo, hi, w) * hole;
        // The sides of the opening: light sill, dark underneath of the lintel.
        let cheek = mix(s.albedo * (0.62 - 0.34 * step(hi.y, q.y)), mix(s.albedo, vec3f(0.55, 0.52, 0.47), 0.6 * f32(kind == 1)), step(q.y, lo.y));
        let shone = pane(q + sun * sunk, lo, hi, w + 0.02 + sunk * 0.05);
        let shade = 1.0 - sunny * (1.0 - shone);
        s.albedo = mix(s.albedo, cheek, hole);
        let span = hi - lo;
        let b = min(q - lo, hi - q);
        var glass = seen;
        var back = mix(vec3f(0.02, 0.026, 0.032), i.col * 0.35, 0.3 * h);
        // Behind a wall of glass a room has several panes, lit together.
        let who = select(h, hash21(vec2f(floor(cell.x / 3.0), cell.y) + vec2f(seed, 35.0)), kind == 5);
        var warm = mix(vec3f(1.0, 0.72, 0.40), vec3f(0.85, 0.92, 1.0), step(0.78, more(who, 17.0)));
        // Whole floors stay lit in offices, others are dark.
        if (kind >= 4) { lit *= 0.35 + 1.3 * hash21(vec2f(cell.y, seed * 1.3)); warm = mix(warm, vec3f(1.0, 0.90, 0.72), 0.5); }
        let on = step(who, lit * night) * night;
        var shine = warm * (0.80 + 0.9 * more(who, 31.0) * more(who, 31.0));
        var rim = 0.055;
        if (kind == 2) {
            // A door with two panels and a handle.
            let p = (q - lo) / span;
            let deep = max(pane(p, vec2f(0.16, 0.08), vec2f(0.84, 0.42), w / span), pane(p, vec2f(0.16, 0.5), vec2f(0.84, 0.92), w / span));
            var c = i.col2 * (0.85 + 0.2 * dirt.r);
            if (style == 1u) { c = mix(vec3f(0.20, 0.10, 0.05), i.col2 * 0.6, step(0.5, own)); }
            c *= (1.0 - 0.22 * deep) * (1.0 - dusty * 0.5) * skin;
            c = mix(c, vec3f(0.5, 0.42, 0.25), near * step(length((p - vec2f(0.9, 0.46)) * span), 0.045));
            s.albedo = mix(s.albedo, c * shade, seen);
            glass = 0.0;
        } else if (kind == 6 || (kind == 3 && (h > 1.0 - 0.10 - 0.42 * step(0.5, night)))) {
            // Roller shutters: of the works, and of shops that are closed.
            q = f + into * min(sunk, 0.13);
            let open = select(0.0, step(0.72, h) * (0.35 + 0.5 * more(h, 7.0)), kind == 6 && night < 0.5) * hi.y;
            let slat = fract(q.y / 0.11);
            let far = 1.0 - smoothstep(0.03, 0.09, w.y);
            var c = select(i.col2 * 1.15, mix(vec3f(0.36, 0.37, 0.37), cloth(more(h, 23.0)), 0.55 * step(0.5, more(h, 11.0))), kind == 3);
            c *= (1.0 + far * (0.24 * slat - 0.14)) * (0.8 + 0.3 * dirt.r) * (1.0 - 0.35 * run);
            c = mix(c, vec3f(0.24, 0.105, 0.045), 0.6 * smoothstep(0.62, 0.9, runs * 0.55 + dirt.g * 0.45 + 0.14 * exp(-q.y * 2.0)));
            c = mix(c, vec3f(0.03), smoothstep(0.05, 0.0, abs(q.y - open)) * step(0.01, open));
            let within = room(q, into, size, 9.0, h) * 0.10;
            let up = smoothstep(open - w.y, open + w.y, q.y);
            c = mix(within, c * shade, up);
            s.albedo = mix(s.albedo, c, seen);
            glass = 0.0;
        } else {
            var c = back;
            var g = shine;
            if (kind == 5) { c = i.col * (0.42 + 0.22 * more(h, 7.0)); }
            if (near > 0.0) {
                let deeper = q + into * 0.05;
                let p = (deeper - lo) / span;
                var inside = room(q, into, size, 3.6, h);
                var cover = 0.0;
                var stuff = vec3f(0.6);
                let k = more(h, 43.0);
                if (kind == 1) {
                    if (k < 0.55) {
                        // Curtains, drawn back further in some rooms than in others.
                        let gap = select(0.10 + 0.32 * more(h, 61.0), 0.5, k < 0.10);
                        cover = max(smoothstep(gap + 0.02, gap - 0.02, p.x), smoothstep(1.0 - gap - 0.02, 1.0 - gap + 0.02, p.x));
                        stuff = mix(vec3f(0.62, 0.57, 0.46), cloth(more(h, 73.0)), 0.75 * step(0.55, more(h, 83.0))) * (0.72 + 0.28 * sin(deeper.x * 44.0) * (1.0 - smoothstep(0.03, 0.08, w.x)));
                    } else if (k < 0.75) {
                        cover = step(0.35 + 0.5 * more(h, 61.0), p.y);
                        stuff = vec3f(0.62, 0.58, 0.48) * (0.85 + 0.15 * step(0.5, fract(deeper.y / 0.07)));
                    }
                } else if (kind == 3) {
                    inside = goods(q, into, size, h, foot) * mix(1.9, 1.4, night);
                } else {
                    // Blinds hang to different heights, and lamps run along the ceilings.
                    cover = step(select(1.0, 0.25 + 0.75 * more(h, 61.0), k < 0.6), p.y);
                    stuff = vec3f(0.55, 0.56, 0.55) * (0.88 + 0.12 * step(0.5, fract(deeper.y / 0.08)));
                    if (kind == 5) {
                        cover *= step(0.6, more(h, 67.0));
                        stuff *= i.col * 1.6 + 0.04;
                        inside *= mix(i.col * 3.0, vec3f(1.0), night * 0.7);
                    }
                    let up = (size.y - 0.4 - q.y) / max(into.y, 1e-3);
                    let x = fract((q.x + into.x * up) / 1.2);
                    inside += vec3f(0.95) * step(0.0, into.y) * step(up, 7.0) * step(fract(up / 2.2), 0.3) * step(abs(x - 0.5), 0.14) * night * 1.6;
                }
                cover = clamp(cover, 0.0, 1.0);
                // By day a room is dark behind its window. A curtain catches the sun.
                let day = mix(inside * select(0.13, 0.34, kind == 3), stuff * 0.32 * shade, cover);
                c = mix(c, day, near * select(1.0, 0.45, kind == 5));
                g = mix(g, warm * mix(inside * 2.0, stuff * 0.8, cover) * (0.75 + 1.0 * more(who, 31.0)), near);
            }
            // Bars between the panes, and a grille before the windows of some houses.
            let bar = abs(fract((q.x - lo.x) / span.x * bars + 0.5) - 0.5) * span.x / bars;
            var frames = select(1.0 - smoothstep(rim, rim + foot, min(b.x, b.y)), 0.0, foot > 0.5);
            if (bars > 1.0) { frames = max(frames, (1.0 - smoothstep(0.02, 0.02 + w.x, bar)) * step(bar, b.x + 0.01)); }
            if (kind == 1 && span.y > 1.5) { frames = max(frames, 1.0 - smoothstep(0.02, 0.02 + w.y, abs(q.y - hi.y + 0.42))); }
            if (kind == 1 && style < 3u && own > 0.4 && cell.y < 1.5 && mask == 1.0) {
                let g2 = f + into * 0.04;
                let grille = max(1.0 - smoothstep(0.008, 0.008 + w.x, abs(fract(g2.x / 0.16) - 0.5) * 0.16), 1.0 - smoothstep(0.008, 0.008 + w.y, abs(fract(g2.y / 0.5) - 0.5) * 0.5));
                frames = max(frames, grille * near * (1.0 - smoothstep(0.02, 0.06, w.x)) * 0.8);
            }
            if (kind == 5) {
                frame = i.col2 * 0.8;
                let floor_edge = pane(q, vec2f(-9.0, 0.0), vec2f(99.0, 0.22 * size.y), w);
                c = mix(c, i.col * 0.55, floor_edge);
                g *= 1.0 - floor_edge;
            }
            frames *= seen;
            glass = seen * (1.0 - frames);
            s.albedo = mix(s.albedo, frame * shade, frames);
            s.albedo = mix(s.albedo, c, glass);
            s.gloss = max(s.gloss * (1.0 - hole), glass * 0.95);
            s.metal = glass * select(0.05, 0.30, kind == 5);
            // No two panes stand quite alike, so each mirrors its own piece of sky.
            let tilt = (vec2f(more(h, 97.0), more(h, 113.0)) - 0.5) * select(0.05, 0.09, kind == 5);
            s.n = normalize(s.n + (side * tilt.x + vec3f(0.0, 0.0, tilt.y)) * glass);
            s.glow = g * glass * on;
        }
        s.albedo = mix(s.albedo, rail.rgb, rail.a);
        s.glow *= 1.0 - rail.a;
        s.gloss *= 1.0 - rail.a;
    } else {
        s.albedo *= skin;
    }
    s.albedo *= 1.0 - wet * 0.22 * (1.0 - min(s.gloss, 1.0));
    return s;
}
fn fine_roof(i: VOut) -> Surf {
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
    let foot = foot_of(i.p);
    let dirt = textureSample(noise_tex, wrap, (i.p.xy + i.p.zz) / 13.0);
    let steep = length(i.ln.xy);
    // Down the slope, and across it.
    let g = select(vec2f(1.0, 0.0), i.ln.xy / max(steep, 1e-3), steep > 0.03);
    let a = dot(q, g) / max(i.ln.z, 0.3);
    let c = dot(q, vec2f(-g.y, g.x));
    let d = i.dir;
    let across = vec3f(-g.y * d.x - g.x * d.y, -g.y * d.y + g.x * d.x, 0.0);
    let edge = i.size.xy - abs(q);
    let rim = min(edge.x, edge.y);
    let close = 1.0 - smoothstep(60.0, 150.0, distance(i.p, G.cam.xyz));
    var fine = vec4f(0.5, 0.0, 0.5, 0.5);
    if (close > 0.0) { fine = mix(fine, grit(q + seed, 3.1, foot), close); }
    switch (i.id.x) {
        case 9u: {
            // Clay tiles, each a little different, with moss and soot where water stands.
            let row = a / 0.36;
            let at = vec2f(c / 0.27 + 0.5 * fract(floor(row) * 0.5) * 2.0, row);
            let fade = 1.0 - smoothstep(0.07, 0.24, foot);
            let one = hash21(floor(at) + seed);
            let lip = smoothstep(0.0, 0.22, fract(at.y));
            s.n = normalize(s.n + across * cos(fract(at.x) * 6.2832) * 0.34 * fade);
            s.albedo *= mix(0.86, (0.72 + 0.34 * one) * (0.5 + 0.5 * lip), fade) * (0.86 + 0.3 * dirt.r);
            let old = smoothstep(0.46, 0.80, dirt.g * 0.6 + dirt.b * 0.4 + (own - 0.5) * 0.3);
            s.albedo = mix(s.albedo, s.albedo * vec3f(0.42, 0.45, 0.38) + 0.008, old * 0.65);
            // The ridge is capped.
            let cap = 1.0 - smoothstep(0.16, 0.18 + foot, abs(a));
            s.albedo = mix(s.albedo, i.col * 1.12 * (0.8 + 0.25 * step(0.08, fract(c / 0.45))), cap * step(0.03, steep));
        }
        case 13u: {
            // Ribbed sheets that overlap, bleach and rust.
            let rib = 1.0 - smoothstep(0.05, 0.16, foot);
            s.n = normalize(s.n + across * cos(c * 31.0) * 0.42 * rib);
            let sheet = vec2f(c / 0.86, (a + 40.0) / 2.9);
            let one = hash21(floor(sheet) + seed);
            let lap = 1.0 - smoothstep(0.0, 0.05 + foot, fract(sheet.y) * 2.9);
            let joint = 1.0 - smoothstep(0.0, 0.03 + foot, fract(sheet.x) * 0.86);
            let seams = 1.0 - smoothstep(0.15, 0.5, foot);
            s.albedo *= (0.86 + 0.22 * (dirt.g - 0.3)) * (1.0 + (one - 0.5) * 0.16 * seams - (lap * 0.28 + joint * 0.14) * seams);
            let bright = max(i.col.r, max(i.col.g, i.col.b));
            let age = own * own * (1.0 - 0.7 * smoothstep(0.35, 0.7, bright));
            let run = textureSampleLevel(grit_tex, wrap, vec2f(c / 13.0 + seed * 0.37, a / 44.0), log2(foot * 512.0 / 13.0)).b;
            let rust = smoothstep(0.76 - age * 0.34, 1.06 - age * 0.30, dirt.b * 0.55 + run * 0.45 + exp(-fract(sheet.y) * 5.0) * 0.10 * seams + (one - 0.5) * 0.10 * seams);
            s.albedo = mix(s.albedo, mix(vec3f(0.23, 0.105, 0.05), vec3f(0.11, 0.055, 0.035), run) * (0.8 + 0.4 * fine.r), rust * 0.85);
            s.gloss = 0.22 * (1.0 - rust);
        }
        case 14u: {
            // Thatch in layers, combed down the slope.
            let straw = textureSampleLevel(grit_tex, wrap, vec2f(c / 2.4, a / 9.0), log2(foot * 512.0 / 2.4)).b;
            let layer = fract(a / 0.75 + dirt.g * 0.5);
            let fade = 1.0 - smoothstep(0.12, 0.5, foot);
            s.albedo *= (0.62 + 0.3 * dirt.r + 0.55 * (straw - 0.4)) * (1.0 - 0.32 * fade * smoothstep(0.75, 1.0, layer));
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
            let path = max(1.0 - smoothstep(1.2, 1.35 + fwidth(walk), walk + (fine.a - 0.5) * 0.3), 1.0 - smoothstep(1.0, 1.15 + fwidth(rim), rim + (fine.a - 0.5) * 0.3));
            let turf = i.col * (0.62 + dirt.r * 0.45 + fine.a * 0.42 + (fine.r - 0.5) * 0.3);
            let dry = mix(turf, vec3f(0.36, 0.27, 0.10) * (0.7 + 0.5 * fine.r), 0.5 * smoothstep(0.5, 0.8, dirt.b));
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
            let r1 = textureSample(noise_tex, wrap, q / 6.0 + vec2f(t * 0.03, t * 0.02)).rg;
            let r2 = textureSample(noise_tex, wrap, q / 4.3 - vec2f(t * 0.025, -t * 0.03)).gb;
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
            let cross = (a + 7.0 * hash21(vec2f(floor(strip), seed))) / 7.5;
            let seams = 1.0 - smoothstep(0.10, 0.45, foot);
            let joint = max(1.0 - smoothstep(0.03, 0.05 + foot, fract(strip) * 1.05), 1.0 - smoothstep(0.03, 0.05 + foot, fract(cross) * 7.5)) * seams;
            var b = vec3f(0.24, 0.23, 0.22);
            if (own < 0.45) {
                b = vec3f(0.105, 0.104, 0.108) * (1.0 + 0.24 * (hash21(vec2f(floor(strip), floor(cross) + seed)) - 0.5) * seams) * (1.0 - 0.4 * joint);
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
            s.albedo *= 1.0 + 0.25 * (1.0 - smoothstep(0.0, 0.02 + foot * 0.1, abs(pond - 0.5))) * close;
            s.gloss = max(s.gloss, wet * 0.75 * smoothstep(0.50, 0.56, pond));
        }
    }
    s.albedo *= 1.0 - wet * 0.3;
    s.gloss = max(s.gloss, wet * 0.3);
    return s;
}
@fragment fn fs(i: VOut) -> @location(0) vec4f {
    var s: Surf;
    if (G.fine.x < 0.5) { s = plain_front(i); } else if (i.ln.z > 0.35) { s = fine_roof(i); } else { s = fine_front(i); }
    if (G.misc.x > 0.0) {
        let g = dot(s.albedo, vec3f(0.3, 0.55, 0.15));
        s.albedo = mix(s.albedo, vec3f(g * 0.6 + 0.12), G.misc.x * 0.75);
    }
    return vec4f(light(i.p, s), 1.0);
}
