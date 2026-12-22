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
@fragment fn fs(i: VOut) -> @location(0) vec4f {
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
    if (G.misc.x > 0.0) {
        let g = dot(s.albedo, vec3f(0.3, 0.55, 0.15));
        s.albedo = mix(s.albedo, vec3f(g * 0.6 + 0.12), G.misc.x * 0.75);
    }
    return vec4f(light(i.p, s), 1.0);
}
