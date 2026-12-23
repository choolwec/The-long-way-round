// Ground, roads, vehicles, trees and street furniture. Material numbers match mesh.rs.
struct VIn { @location(0) pos: vec3f, @location(1) nrm: vec4f, @location(2) col: vec4f, @location(3) uv: vec2i };
struct IIn { @location(4) pos: vec3f, @location(5) scale: f32, @location(6) dir: vec2f, @location(7) pitch: f32, @location(8) flags: u32, @location(9) col: vec4f };
struct VOut {
    @builtin(position) clip: vec4f,
    @location(0) p: vec3f,
    @location(1) n: vec3f,
    @location(2) col: vec4f,
    @location(3) uv: vec2f,
    @location(4) @interpolate(flat) mat: u32,
    @location(5) @interpolate(flat) flags: u32,
};
fn material(w: f32) -> u32 { return u32(round(w * 127.0)); }

@vertex fn vs_static(v: VIn) -> VOut {
    var o: VOut;
    var p = v.pos;
    o.mat = material(v.nrm.w);
    if (o.mat == 2u) {
        // Paint floats a little nearer the camera with distance.
        p += (G.cam.xyz - p) * 0.0012;
    }
    o.p = p;
    o.n = v.nrm.xyz;
    o.col = v.col;
    o.uv = vec2f(v.uv) / 32.0;
    o.flags = 0u;
    o.clip = G.view_proj * vec4f(p, 1.0);
    return o;
}
fn place(v: VIn, i: IIn) -> VOut {
    var o: VOut;
    var q = v.pos;
    var pitch = i.pitch;
    var n = v.nrm.xyz;
    if ((i.flags & 1024u) != 0u) {
        // A size for each axis, with y and z packed where the pitch would be.
        let k = vec3f(i.scale, unpack2x16float(bitcast<u32>(i.pitch)));
        q *= k;
        n = normalize(n / k);
        pitch = 0.0;
    } else if ((i.flags & 32u) != 0u) { q.x *= i.scale; } else { q *= i.scale; }
    o.mat = material(v.nrm.w);
    if ((i.flags & 64u) != 0u && o.mat == 9u) {
        let t = G.cam.w * 1.3 + i.pos.x * 0.1 + i.pos.y * 0.07;
        q += vec3f(sin(t), cos(t * 0.8), 0.0) * 0.012 * q.z * (1.0 + 2.0 * G.look.w);
    }
    let cp = cos(pitch);
    let sp = sin(pitch);
    q = vec3f(q.x * cp - q.z * sp, q.y, q.x * sp + q.z * cp);
    n = vec3f(n.x * cp - n.z * sp, n.y, n.x * sp + n.z * cp);
    let d = i.dir;
    o.p = i.pos + vec3f(q.x * d.x - q.y * d.y, q.x * d.y + q.y * d.x, q.z);
    o.n = vec3f(n.x * d.x - n.y * d.y, n.x * d.y + n.y * d.x, n.z);
    o.col = v.col;
    if (o.mat == 10u) { o.col = vec4f(i.col.rgb * v.col.rgb, i.col.a); }
    if (o.mat == 9u) { o.col = vec4f(v.col.rgb * i.col.rgb * 2.0, 1.0); }
    o.uv = vec2f(v.uv) / 32.0;
    o.flags = i.flags;
    return o;
}
@vertex fn vs_inst(v: VIn, i: IIn) -> VOut {
    var o = place(v, i);
    o.clip = G.view_proj * vec4f(o.p, 1.0);
    return o;
}

fn nz(p: vec2f, s: f32) -> vec4f { return textureSample(noise_tex, wrap, p / s); }

// Roads, land and stone with their fine parts. What is small is only worked out near the camera.
fn fine_ground(i: VOut, dist: f32) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = srgb(i.col.rgb);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let wet = G.ground.w;
    let p = i.p.xy;
    let foot = foot_of(i.p);
    let near = 1.0 - smoothstep(45.0, 120.0, dist);
    let mid = 1.0 - smoothstep(180.0, 420.0, dist);
    // Seen from far off this pattern is one even tone.
    var a = vec4f(0.5);
    if (i.mat == 3u) {
        // Wide and turned, because grass covers so much ground that a small pattern would show.
        if (foot < 20.0) { a = broad(vec2f(p.x * 0.92 + p.y * 0.39, p.y * 0.92 - p.x * 0.39), 57.0, foot); }
    } else if (foot < 5.0) {
        a = broad(p, 23.0, foot);
    }
    let b = nz(p, 97.0);
    switch (i.mat) {
        case 0u: {
            // Tar: stones, cracks, older and newer stretches.
            var k = 0.86 + (a.r - 0.5) * 0.20 + (b.g - 0.5) * 0.30;
            if (mid > 0.0) {
                k *= 1.0 - grit(p, 13.0, foot).g * 0.34 * mid;
                if (near > 0.0) {
                    let g = grit(p, 1.9, foot);
                    k *= 1.0 + (g.r - 0.5) * 0.50 * near;
                    k += smoothstep(0.78, 0.95, g.a) * 0.20 * near * step(0.5, a.b);
                }
            }
            let mended = nz(p, 41.0);
            k *= 1.0 - smoothstep(0.66, 0.70, mended.b) * 0.13;
            s.albedo *= k;
            s.albedo = mix(s.albedo, vec3f(0.30, 0.20, 0.125), 0.16 * smoothstep(0.45, 0.85, b.r) * (1.0 - wet));
            if (wet > 0.0) {
                // Water stands in the hollows and mirrors the sky.
                let pool = smoothstep(0.545, 0.60, mended.r * 0.62 + a.g * 0.38) * smoothstep(0.992, 0.999, s.n.z);
                s.gloss = wet * mix(0.42 + 0.2 * b.r, 0.97, pool);
                s.metal = wet * mix(0.05, 0.20, pool);
                s.albedo *= 1.0 - wet * mix(0.45, 0.66, pool);
                if (near > 0.0) {
                    let t = G.cam.w * 0.35;
                    let r = (broad(p + vec2f(t, t * 0.6), 2.3, foot).rg + broad(p - vec2f(t * 0.7, t), 1.7, foot).gb - 1.0) * near;
                    s.n = normalize(s.n + vec3f(r * mix(0.05, 0.03 + 0.06 * G.look.w, pool), 0.0));
                }
            }
        }
        case 1u: {
            // Paving: square slabs on pavements, small bricks on paved roads.
            let brick = i.col.r - i.col.b > 0.17;
            var q = p * 1.25;
            if (brick) { q = p * vec2f(4.4, 8.8); q.x += 0.5 * (floor(q.y) - 2.0 * floor(q.y * 0.5)); }
            let g = abs(fract(q) - 0.5);
            let scale = select(vec2f(1.25), vec2f(4.4, 8.8), brick);
            let w = foot * scale;
            let line = smoothstep(vec2f(0.5) - w * 1.2 - select(0.02, 0.05, brick), vec2f(0.5), g);
            let fade = 1.0 - smoothstep(0.15, 0.6, max(w.x, w.y));
            let joint = max(line.x, line.y) * fade;
            let one = hash21(floor(q)) - 0.5;
            s.albedo *= (0.84 + a.g * 0.28 + (b.g - 0.5) * 0.2) * (1.0 + one * 0.20 * fade) * (1.0 - joint * 0.36);
            if (near > 0.0) {
                let d = grit(p, 2.3, foot);
                s.albedo *= 1.0 + ((d.r - 0.5) * 0.28 - d.g * 0.25) * near;
                // Weeds and dust in the joints.
                s.albedo = mix(s.albedo, vec3f(0.085, 0.095, 0.04), joint * near * smoothstep(0.55, 0.75, a.b) * 0.5);
            }
            s.albedo = mix(s.albedo, vec3f(0.36, 0.215, 0.125), 0.30 * smoothstep(0.50, 0.78, a.r * 0.5 + b.b * 0.5));
            s.albedo *= 1.0 - wet * 0.35;
            s.gloss = wet * (0.25 + 0.5 * smoothstep(0.5, 0.6, a.b));
        }
        case 2u: {
            // Road paint, chipped where tyres cross it. It stays bright enough to read.
            let g = grit(p, 2.6, foot);
            let worn = smoothstep(0.26, 0.60, a.b * 0.55 + a.r * 0.45);
            s.albedo *= mix(0.70, 0.96, worn);
            let chip = smoothstep(0.60, 0.72, g.r * 0.45 + g.a * 0.2 + (1.0 - worn) * 0.35 + g.g * 0.3) * near;
            s.albedo = mix(s.albedo, vec3f(0.075), chip * 0.75);
            s.gloss = wet * 0.4;
        }
        case 3u: { s = fine_land(i, s, a, b, foot, near, mid); }
        case 4u: {
            // Concrete: pour marks, streaks down upright faces, joints between kerbstones.
            s.albedo *= 0.80 + a.r * 0.22 + b.g * 0.16;
            let run = grit_run(vec2f(i.uv.x, i.p.z), foot);
            let up = 1.0 - smoothstep(0.3, 0.7, abs(s.n.z));
            s.albedo *= 1.0 - up * 0.35 * smoothstep(0.5, 0.85, run);
            if (near > 0.0) {
                let g = grit(p + i.p.zz, 2.1, foot);
                s.albedo *= 1.0 + ((g.r - 0.5) * 0.26 - g.g * 0.3) * near;
                let j = abs(fract(i.uv.x) - 0.5);
                s.albedo *= 1.0 - 0.35 * near * smoothstep(0.5 - 0.012 - foot, 0.5, j) * (1.0 - smoothstep(0.05, 0.2, foot));
            }
            s.albedo = mix(s.albedo, vec3f(0.36, 0.215, 0.125), 0.22 * smoothstep(0.55, 0.85, a.b));
            s.albedo *= 1.0 - wet * 0.3;
            s.gloss = wet * 0.2;
        }
        default: {
            // Dirt: damp and dry, stones, the washboard of a dry season.
            s.albedo *= 0.74 + a.r * 0.30 + (b.r - 0.5) * 0.35;
            s.albedo = mix(s.albedo, s.albedo * vec3f(1.12, 0.92, 0.80), smoothstep(0.4, 0.7, b.b));
            if (near > 0.0) {
                let g = grit(p, 2.7, foot);
                s.albedo *= 1.0 + near * ((g.r - 0.5) * 0.36 + 0.45 * smoothstep(0.80, 0.95, g.a) * step(0.45, a.g) - g.g * 0.22);
            }
            let pool = smoothstep(0.55, 0.60, a.g * 0.6 + a.b * 0.4);
            s.albedo *= 1.0 - wet * mix(0.35, 0.6, pool);
            s.gloss = wet * mix(0.15, 0.9, pool);
        }
    }
    return s;
}
// Smooth noise worked out exactly: a texture would show its steps when it is stretched this far. The slope comes after the height.
fn hills(p: vec2f) -> vec3f {
    let c = floor(p);
    let f = p - c;
    let t = f * f * (3.0 - 2.0 * f);
    let k = vec2f(1.0, 0.0);
    let o = hash21(c);
    let x = hash21(c + k) - o;
    let y = hash21(c + k.yx) - o;
    let xy = hash21(c + 1.0) - o - x - y;
    return vec3f(o + x * t.x + y * t.y + xy * t.x * t.y, 6.0 * f * (1.0 - f) * (vec2f(x, y) + xy * t.yx));
}
fn grit_run(q: vec2f, foot: f32) -> f32 { return textureSampleLevel(grit_tex, wrap, vec2f(q.x / 11.0, q.y / 38.0), log2(foot * 512.0 / 11.0)).b; }
// Grass, soil, fields and the open ground of a town; alpha says how built up it is.
fn fine_land(i: VOut, base: Surf, a: vec4f, b: vec4f, foot: f32, near: f32, mid: f32) -> Surf {
    var s = base;
    let wet = G.ground.w;
    let p = i.p.xy;
    let town = i.col.a * step(i.col.a, 0.995);
    // Turned and at another size, so that the pattern never lines up with itself.
    let far = nz(vec2f(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8), 613.0);
    let red = srgb(vec3f(0.60, 0.405, 0.29));
    let country = 1.0 - smoothstep(0.02, 0.25, town);
    let verge = step(0.995, i.col.a);

    s.albedo *= mix(vec3f(1.0), vec3f(0.92, 0.88, 1.0), verge);
    // Greener and drier stretches.
    let dry = far.g * 0.5 + b.r * 0.3 + a.b * 0.2;
    s.albedo = mix(s.albedo * vec3f(0.50, 0.68, 0.55), s.albedo * vec3f(1.06, 0.92, 0.94), smoothstep(0.32, 0.66, dry));

    s.albedo = mix(vec3f(dot(s.albedo, vec3f(0.35, 0.50, 0.15))) * vec3f(1.05, 1.0, 0.8), s.albedo, 0.84);

    // Fields: each its own shade, in rows, with a rough strip around it.
    let crop = smoothstep(0.55, 0.95, i.uv.x / 8.0) * (1.0 - verge);
    if (crop > 0.0) {
        let q = vec2f(p.x * 0.93937 - p.y * 0.34290, p.x * 0.34290 + p.y * 0.93937);
        let c = q / vec2f(210.0, 130.0);
        let id = floor(c);
        let h = hash21(id + 0.5);
        let e = (0.5 - abs(fract(c) - 0.5)) * vec2f(210.0, 130.0);
        let rim = min(e.x, e.y) + (a.r - 0.5) * 5.0;
        let ran = select(q.x, q.y, h > 0.5);
        let rows = sin(ran * 3.9 + (a.g - 0.5) * 1.5) * (1.0 - smoothstep(0.12, 0.45, foot));
        let passes = smoothstep(0.42, 0.5, abs(fract(ran / 14.0) - 0.5)) * (1.0 - smoothstep(1.5, 5.0, foot));
        let field = s.albedo * (0.80 + 0.36 * fract(h * 7.0)) * (1.0 + 0.24 * rows - 0.10 * passes);
        s.albedo = mix(s.albedo, field, crop * smoothstep(2.0, 4.0, rim));
        s.albedo = mix(s.albedo, s.albedo * vec3f(0.62, 0.74, 0.55), crop * (1.0 - smoothstep(1.5, 5.0, rim)) * 0.8);
    }

    // Red earth shows where the grass is thin.
    let thin = b.b * 0.42 + a.r * 0.26 + far.b * 0.32 + town * 0.20;
    var bare = smoothstep(0.52, 0.76, thin + (mid * (a.g - 0.5)) * 0.12) * (0.45 + 0.55 * smoothstep(2.5, 8.0, i.p.z));
    var tuft = 0.5;
    var grain = 0.5;
    if (mid > 0.0) {
        // Clumps as wide as a stride, then stalks between them.
        let g = grit(vec2f(p.x * 0.6 - p.y * 0.8, p.x * 0.8 + p.y * 0.6), 41.0, foot);
        let clump = smoothstep(0.10, 0.90, g.a * 0.42 + (g.r - 0.5) * 0.5 + a.b * 0.62 - 0.05);
        tuft = mix(0.5, clump, mid);
        bare = clamp(bare + (0.5 - clump) * 1.3 * mid * bare, 0.0, 1.0);
        if (near > 0.0) {
            let f = grit(vec2f(p.y, -p.x), 3.4, foot);
            tuft = mix(tuft, tuft * 0.6 + clamp(f.a * 0.6 + (f.b - 0.5) * 0.7 + 0.2, 0.0, 1.0) * 0.4, near);
            grain = mix(0.5, f.r, near);
        }
    }
    // Footpaths follow a level line of a slow pattern: they wind, part and never repeat.
    var path = 0.0;
    if (town < 0.7 && foot < 3.0) {
        let one = hills(p / 118.0);
        let two = hills(p.yx / 47.0 + 7.3);
        let m = one.x + 0.45 * two.x;
        // Metres to the line: how far off it is, by how fast the pattern climbs here.
        let climb = clamp(length(one.yz / 118.0 + two.zy * 0.45 / 47.0), 0.0045, 0.05);
        let off = min(abs(m - 0.52), abs(m - 0.88)) / climb + (a.r - 0.5) * 1.6;
        path = (1.0 - smoothstep(0.45, 0.95 + foot, off + (tuft - 0.5) * 0.5)) * (1.0 - smoothstep(1.2, 3.0, foot)) * (1.0 - verge) * step(1.2, i.p.z);
    }
    s.albedo = mix(s.albedo, red * (0.80 + 0.3 * a.g), bare * 0.52);
    s.albedo *= 0.60 + tuft * 0.62 * (1.0 - bare * 0.65) + 0.20 * bare + a.r * 0.22 + (grain - 0.5) * 0.75;
    s.albedo = mix(s.albedo, s.albedo * vec3f(1.28, 1.12, 1.0), smoothstep(0.55, 0.95, tuft) * 0.5);
    s.albedo = mix(s.albedo, red * (1.10 + 0.35 * (grain - 0.5)), path * 0.85);

    // The middle of a town is paved, but soil and weeds come through.
    let core = smoothstep(0.6, 0.85, town);
    if (core > 0.0) {
        let k = b.r * 0.55 + a.g * 0.33 + (tuft - 0.5) * 0.22 * mid;
        let paved = smoothstep(0.345, 0.385, k);
        let soil = 1.0 - smoothstep(0.0, 0.055, abs(k - 0.345));
        let slab = abs(fract(p * 0.2) - 0.5);
        let sw = foot * 0.2;
        let seam = max(smoothstep(0.49 - sw, 0.5, slab.x), smoothstep(0.49 - sw, 0.5, slab.y)) * (1.0 - smoothstep(0.1, 0.4, sw));
        var stone = srgb(vec3f(0.49, 0.475, 0.45)) * (0.80 + a.r * 0.34) * (1.0 + (hash21(floor(p * 0.2)) - 0.5) * 0.14) * (1.0 - seam * 0.35) * (1.0 + (grain - 0.5) * 0.4);
        stone = mix(stone, srgb(vec3f(0.30, 0.34, 0.20)), seam * smoothstep(0.5, 0.75, a.b) * mid * 0.6);
        stone = mix(stone, red * 0.95, 0.24 * smoothstep(0.5, 0.75, a.b * 0.5 + b.g * 0.5));
        let weeds = mix(srgb(vec3f(0.40, 0.44, 0.22)) * (0.55 + 0.75 * tuft + (grain - 0.5) * 0.4), red * vec3f(0.78, 0.80, 0.88) * (0.8 + 0.4 * grain), clamp(soil * 0.8 + smoothstep(0.55, 0.75, a.b) * 0.5, 0.0, 1.0));
        s.albedo = mix(s.albedo, mix(weeds, stone, paved), core * 0.94);
        s.gloss = wet * 0.7 * core * paved * smoothstep(0.52, 0.60, a.b * 0.6 + a.g * 0.4);
    }
    // Rock on steep banks, wet sand at the water's edge.
    let steep = smoothstep(0.90, 0.80, s.n.z) * country;
    if (steep > 0.0) {
        let strata = broad(vec2f((p.x + p.y) * 0.3, i.p.z * 3.0 + a.r * 2.0), 29.0, foot * 2.2).g;
        s.albedo = mix(s.albedo, vec3f(0.27, 0.18, 0.12) * (0.55 + 0.9 * strata), steep * 0.75);
    }
    let shore = 1.0 - smoothstep(0.05, 0.75, i.p.z + (a.r - 0.5) * 0.5);
    s.albedo *= 1.0 - 0.45 * shore;
    s.gloss = max(s.gloss, shore * 0.35);
    s.albedo *= 1.0 - wet * 0.3;
    if (G.misc.y > 0.0) {
        let z = textureSampleLevel(zone_tex, clampy, p / 6000.0 + 0.5, 0.0);
        s.albedo = mix(s.albedo, srgb(z.rgb), z.a * G.misc.y);
    }
    return s;
}

@fragment fn fs(i: VOut, @builtin(front_facing) front: bool) -> @location(0) vec4f {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = srgb(i.col.rgb);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let night = G.sun_col.w;
    let wet = G.ground.w;
    let dist = distance(i.p, G.cam.xyz);
    // Paint, metal, glass and lamps need no patterns.
    var a = vec4f(0.0);
    var b = vec4f(0.0);
    var fine = 0.0;
    let ground = G.fine.x > 0.5 && i.mat <= 5u;
    if (!ground && (i.mat <= 5u || i.mat == 18u)) {
        a = nz(i.p.xy, 9.0);
        b = nz(i.p.xy, 97.0);
        fine = nz(i.p.xy, 1.7).r;
    }
    let close = 1.0 - smoothstep(40.0, 160.0, dist);
    if (ground) { s = fine_ground(i, dist); } else {
    switch (i.mat) {
        case 0u: { // asphalt
            var k = 0.82 + a.r * 0.26 + (b.g - 0.5) * 0.28;
            k *= 1.0 + (fine - 0.5) * 0.35 * close;
            // Darker where tyres run is left to markings; add patches and cracks.
            let patchy = smoothstep(0.66, 0.70, nz(i.p.xy, 41.0).b);
            k *= 1.0 - patchy * 0.13;
            s.albedo *= k;
            s.gloss = wet * (0.35 + 0.5 * smoothstep(0.5, 0.75, b.r));
            s.albedo *= 1.0 - wet * 0.45;
        }
        case 1u: { // paving slabs
            let g = abs(fract(i.p.xy * 1.25) - 0.5);
            let w = fwidth(i.p.xy * 1.25);
            let line = smoothstep(vec2f(0.5) - w * 1.2 - 0.02, vec2f(0.5), g);
            let joint = max(line.x, line.y) * (1.0 - smoothstep(0.15, 0.6, max(w.x, w.y)));
            s.albedo *= (0.86 + a.g * 0.26) * (1.0 - joint * 0.3);
            s.albedo *= 1.0 - wet * 0.35;
            s.gloss = wet * 0.25;
        }
        case 2u: { // road paint, worn
            let worn = smoothstep(0.28, 0.62, a.b * 0.55 + fine * 0.45);
            s.albedo = mix(s.albedo * 0.55, s.albedo * 0.92, worn);
            s.gloss = wet * 0.3;
        }
        case 3u: { // grass and earth; alpha says how built up it is
            let town = i.col.a * step(i.col.a, 0.995);
            let tuft = nz(i.p.xy, 5.3).r;
            let earth = srgb(vec3f(0.60, 0.42, 0.29));
            let bare = smoothstep(0.55, 0.8, b.b * 0.6 + a.r * 0.4 + town * 0.25);
            s.albedo = mix(s.albedo, earth, bare * 0.45);
            // The middle of town is paved, with grass and soil showing through in places.
            let paved = smoothstep(0.6, 0.85, town) * smoothstep(0.36, 0.42, b.r * 0.7 + a.g * 0.3);
            let green = smoothstep(0.6, 0.85, town) * (1.0 - paved);
            s.albedo = mix(s.albedo, srgb(vec3f(0.36, 0.41, 0.24)), green);
            let slab = abs(fract(i.p.xy * 0.2) - 0.5);
            let sw = fwidth(i.p.xy * 0.2);
            let seam = max(smoothstep(0.49 - sw.x, 0.5, slab.x), smoothstep(0.49 - sw.y, 0.5, slab.y)) * (1.0 - smoothstep(0.1, 0.4, max(sw.x, sw.y)));
            s.albedo = mix(s.albedo, srgb(vec3f(0.49, 0.475, 0.45)) * (1.0 - seam * 0.3) * (0.8 + a.r * 0.3), paved * 0.85);
            s.albedo *= 0.72 + tuft * 0.34 + b.r * 0.22 + (fine - 0.5) * 0.4 * close;
            s.albedo *= 1.0 - wet * 0.3;
            if (G.misc.y > 0.0) {
                let z = textureSampleLevel(zone_tex, clampy, i.p.xy / 6000.0 + 0.5, 0.0);
                s.albedo = mix(s.albedo, srgb(z.rgb), z.a * G.misc.y);
            }
        }
        case 4u: { // concrete
            s.albedo *= 0.82 + a.r * 0.2 + b.g * 0.16;
            s.albedo *= 1.0 - wet * 0.3;
        }
        case 5u: { // dirt
            s.albedo *= 0.75 + a.r * 0.35 + (fine - 0.5) * 0.3 * close;
            s.albedo *= 1.0 - wet * 0.35;
            s.gloss = wet * 0.4 * smoothstep(0.55, 0.7, a.g);
        }
        case 6u: { s.gloss = 0.35; s.metal = 0.5; }
        case 7u: { s.gloss = 1.0; s.glow = srgb(vec3f(0.9, 0.75, 0.5)) * night * 0.02; }
        case 8u: { s.glow = s.albedo * (0.25 + night * 5.0); }
        case 9u: { // leaves
            let l = nz(i.p.xy + i.p.zz * 0.7, 2.3).g;
            s.albedo *= 0.7 + l * 0.6;
            s.glow = s.albedo * G.sun_col.rgb * max(dot(-s.n, G.sun.xyz), 0.0) * 0.25 * G.sun.w;
        }
        case 10u: { // car paint and other coloured parts
            s.gloss = 0.7;
            s.albedo *= 0.96;
            if ((i.flags & 128u) != 0u) { s.glow = vec3f(0.25, 0.2, 0.05) * (1.0 + sin(G.cam.w * 6.0)); }
        }
        case 12u: { s.gloss = 0.6; if ((i.flags & 8u) != 0u) { s.glow = vec3f(1.0, 0.93, 0.78) * (1.0 + 5.0 * night); } }
        case 13u: {
            s.gloss = 0.5;
            if ((i.flags & 1u) != 0u) { s.glow = vec3f(2.6, 0.07, 0.04); }
            else if ((i.flags & 8u) != 0u) { s.glow = vec3f(0.45, 0.015, 0.01); }
        }
        case 14u, 15u: {
            let on = select(4u, 2u, i.mat == 14u);
            if ((i.flags & on) != 0u && fract(G.cam.w * 1.4) < 0.55) { s.glow = vec3f(3.0, 1.0, 0.05); }
        }
        case 17u: {
            let which = u32(round(i.col.r * 255.0));
            var c = vec3f(1.0, 0.05, 0.03);
            if (which == 2u) { c = vec3f(1.0, 0.5, 0.02); }
            if (which == 3u) { c = vec3f(0.05, 1.0, 0.35); }
            s.albedo = c * 0.05;
            if (((i.flags >> 8u) & 3u) == which) { s.glow = c * 4.5; }
        }
        case 18u: { s.albedo *= 0.85 + a.r * 0.2; }
        case 19u: {
            if ((i.flags & 16u) != 0u) {
                let blue = step(i.col.r, i.col.b);
                let t = fract(G.cam.w * 2.2);
                s.glow = s.albedo * select(0.2, 9.0, (t < 0.5) == (blue > 0.5));
            }
        }
        default: {}
    }
    }
    if (G.misc.x > 0.0 && i.mat != 9u) {
        // Overlays read best on a paler, greyer city.
        let g = dot(s.albedo, vec3f(0.3, 0.55, 0.15));
        s.albedo = mix(s.albedo, vec3f(g * 0.6 + 0.06), G.misc.x * 0.7);
    }
    return vec4f(light(i.p, s), 1.0);
}
