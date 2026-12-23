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

// Roads, land and stone with their fine parts. One read tells old from new and dusty from clean at any distance. The rest is
// only worked out near the camera: patches and cracks to 120 m, single stones to 60 m. `far` leaves all of that out.
fn fine_ground(i: VOut, to: vec3f, dist: f32, far: bool) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = srgb(i.col.rgb);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let wet = G.ground.w;
    let p = i.p.xy;
    let foot = foot_of(dist, dot(to, s.n) / dist);
    let lod = log2(foot);
    let near = select(1.0 - smoothstep(55.0, 120.0, dist), 0.0, far);
    let close = select(1.0 - smoothstep(28.0, 60.0, dist), 0.0, far);
    if (i.mat == 3u) { return fine_land(i, s, foot, lod, near, close); }
    let a = broad(p, 43.0, lod);
    switch (i.mat) {
        case 0u: {
            // Tar: older and newer stretches, dust, then cracks and stones.
            var k = 0.86 + (a.a - 0.5) * 0.20 + (a.g - 0.5) * 0.30;
            if (near > 0.0) { k *= 1.0 - grit(p, 13.0, lod).g * 0.34 * near; }
            if (close > 0.0) {
                let g = grit(p, 1.9, lod);
                k *= 1.0 + (g.r - 0.5) * 0.50 * close;
                k += smoothstep(0.78, 0.95, g.a) * 0.20 * close * step(0.5, a.b);
            }
            k *= 1.0 - smoothstep(0.66, 0.70, a.b) * 0.13;
            s.albedo = mix(s.albedo * k, vec3f(0.30, 0.20, 0.125), 0.12 * smoothstep(0.45, 0.85, a.r) * (1.0 - wet));
            if (wet > 0.0) {
                // Water stands in the hollows and mirrors the sky.
                let pool = smoothstep(0.545, 0.60, a.r * 0.62 + a.g * 0.38) * smoothstep(0.992, 0.999, s.n.z);
                s.gloss = wet * mix(0.42 + 0.2 * a.b, 0.97, pool);
                s.metal = wet * mix(0.05, 0.20, pool);
                s.albedo *= 1.0 - wet * mix(0.45, 0.66, pool);
                if (near > 0.0) {
                    let r = (broad(p + G.cam.w * vec2f(0.35, 0.21), 2.1, lod).rg - 0.5) * near;
                    s.n = normalize(s.n + vec3f(r * mix(0.07, 0.04 + 0.09 * G.look.w, pool), 0.0));
                }
            }
        }
        case 1u: {
            // Paving: square slabs on pavements, small bricks on paved roads.
            let brick = i.col.r - i.col.b > 0.17;
            let scale = select(vec2f(1.25), vec2f(4.4, 8.8), brick);
            let w = foot * scale;
            let fade = 1.0 - smoothstep(0.15, 0.6, max(w.x, w.y));
            s.albedo *= 0.80 + a.a * 0.28 + a.g * 0.12;
            if (fade > 0.0) {
                var q = p * scale;
                if (brick) { q.x += 0.5 * (floor(q.y) - 2.0 * floor(q.y * 0.5)); }
                let line = smoothstep(vec2f(0.5) - w * 1.2 - select(0.02, 0.05, brick), vec2f(0.5), abs(fract(q) - 0.5));
                let joint = max(line.x, line.y) * fade;
                s.albedo *= (1.0 + (hash21(floor(q)) - 0.5) * 0.20 * fade) * (1.0 - joint * 0.36);
                // Weeds and dust in the joints.
                s.albedo = mix(s.albedo, vec3f(0.085, 0.095, 0.04), joint * near * smoothstep(0.55, 0.75, a.b) * 0.5);
            }
            if (near > 0.0) {
                let d = grit(p, 2.3, lod);
                s.albedo *= 1.0 + ((d.r - 0.5) * 0.28 - d.g * 0.25) * near;
            }
            s.albedo = mix(s.albedo, vec3f(0.36, 0.215, 0.125), 0.30 * smoothstep(0.50, 0.78, a.r * 0.5 + a.b * 0.5));
            s.albedo *= 1.0 - wet * 0.35;
            s.gloss = wet * (0.25 + 0.5 * smoothstep(0.5, 0.6, a.b));
        }
        case 2u: {
            // Road paint, chipped where tyres cross it. It stays bright enough to read.
            let worn = smoothstep(0.26, 0.60, a.b * 0.55 + a.a * 0.45);
            s.albedo *= mix(0.70, 0.96, worn);
            if (near > 0.0) {
                let g = grit(p, 2.6, lod);
                s.albedo = mix(s.albedo, vec3f(0.075), smoothstep(0.60, 0.72, g.r * 0.45 + g.a * 0.2 + (1.0 - worn) * 0.35 + g.g * 0.3) * near * 0.75);
            }
            s.gloss = wet * 0.4;
        }
        case 4u: {
            // Concrete: pour marks, streaks down upright faces, joints between kerbstones.
            s.albedo *= 0.80 + a.a * 0.22 + a.g * 0.16;
            if (near > 0.0) {
                let up = 1.0 - smoothstep(0.3, 0.7, abs(s.n.z));
                if (up > 0.0) { s.albedo *= 1.0 - up * near * 0.35 * smoothstep(0.5, 0.85, textureSampleLevel(grit_tex, wrap, vec2f(i.uv.x / 11.0, i.p.z / 38.0), lod + 5.54).b); }
                let g = grit(p + i.p.zz, 2.1, lod);
                s.albedo *= 1.0 + ((g.r - 0.5) * 0.26 - g.g * 0.3) * near;
                let j = abs(fract(i.uv.x) - 0.5);
                s.albedo *= 1.0 - 0.35 * near * smoothstep(0.5 - 0.012 - foot, 0.5, j) * (1.0 - smoothstep(0.05, 0.2, foot));
            }
            s.albedo = mix(s.albedo, vec3f(0.36, 0.215, 0.125), 0.22 * smoothstep(0.55, 0.85, a.b));
            s.albedo *= 1.0 - wet * 0.3;
            s.gloss = wet * 0.2;
        }
        default: {
            // Dirt: damp and dry, and stones.
            s.albedo *= 0.74 + a.a * 0.30 + (a.r - 0.5) * 0.35;
            s.albedo = mix(s.albedo, s.albedo * vec3f(1.12, 0.92, 0.80), smoothstep(0.4, 0.7, a.b));
            if (near > 0.0) {
                let g = grit(p, 2.7, lod);
                s.albedo *= 1.0 + near * ((g.r - 0.5) * 0.36 + 0.45 * smoothstep(0.80, 0.95, g.a) * step(0.45, a.g) - g.g * 0.22);
            }
            let pool = smoothstep(0.55, 0.60, a.g * 0.6 + a.b * 0.4);
            s.albedo *= (1.0 + vec3f(-0.15, 0.03, 0.10) * G.jitter.w) * (1.0 - wet * mix(0.35, 0.6, pool));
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
    // The four corners at once.
    let h = fract((fract(vec2f(c.x, c.x + 1.0) * 0.1531).xyxy + 3.31) * (fract(vec2f(c.y, c.y + 1.0) * 0.2137).xxyy + 7.17) * 51.73);
    let o = h.x;
    let x = h.y - o;
    let y = h.z - o;
    let xy = h.w - h.y - y;
    return vec3f(o + x * t.x + y * t.y + xy * t.x * t.y, 6.0 * f * (1.0 - f) * (vec2f(x, y) + xy * t.yx));
}
// Grass, soil, fields and the open ground of a town; alpha says how built up it is. One or two reads far off, four close by.
fn fine_land(i: VOut, base: Surf, foot: f32, lod: f32, near: f32, close: f32) -> Surf {
    var s = base;
    let wet = G.ground.w;
    let p = i.p.xy;
    let town = i.col.a * step(i.col.a, 0.995);
    let core = smoothstep(0.6, 0.85, town);
    // Turned against each other and of very different size, so that neither shows that it repeats. From high up the wide one
    // does the work of both, for the other would show there.
    let high = saturate(foot * 0.25 - 0.2);
    var far = vec4f(0.5);
    if (core < 1.0 || high > 0.0) { far = broad(vec2f(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8), 613.0, lod); }
    var a = far.arga * 0.3 + 0.36;
    if (high < 1.0) { a = mix(broad(vec2f(p.x * 0.92 + p.y * 0.39, p.y * 0.92 - p.x * 0.39), 57.0, lod), a, high); }
    let red = srgb(vec3f(0.60, 0.405, 0.29));
    var tuft = 0.5 + (a.a - 0.5) * 0.55 + (a.g - 0.5) * 0.25;
    var grain = 0.5;
    if (near > 0.0) {
        // Clumps as wide as a stride, then stalks between them.
        let g = grit(vec2f(p.x * 0.6 - p.y * 0.8, p.x * 0.8 + p.y * 0.6), 31.0, lod);
        tuft = mix(tuft, smoothstep(0.10, 0.90, g.a * 0.42 + (g.r - 0.5) * 0.5 + a.b * 0.62 - 0.05), near);
        if (close > 0.0) {
            let f = grit(vec2f(p.y, -p.x), 3.4, lod);
            tuft = mix(tuft, tuft * 0.6 + saturate(f.a * 0.6 + (f.b - 0.5) * 0.7 + 0.2) * 0.4, close);
            grain = mix(0.5, f.r, close);
        }
    }
    if (core < 1.0) {
        let verge = i.col.a >= 0.995;
        // Stretches of land are greener or drier, and red earth shows where the grass is thin.
        var dry = far.g * 0.46 + a.r * 0.30 + a.b * 0.24;
        var bare = saturate((a.b * 0.42 + a.a * 0.26 + far.b * 0.32 + town * 0.20) * 5.0 - 2.7) * (0.45 + 0.55 * saturate(i.p.z * 0.18 - 0.45));
        var tint = vec3f(0.0);
        if (town < 0.24) {
            // Open country: the shades of the land run into each other, but by the water it stays green, and so do kept strips.
            let open = select(1.0 - town * 4.17, 0.0, verge);
            s.albedo = mix(s.albedo, vec3f(0.140, 0.172, 0.060), 0.66 * open * saturate(i.p.z * 0.15 - 0.3));
            // Scrub in the wilder parts, in clumps.
            let wild = saturate(far.r * 3.0 + a.r * 2.0 - 2.1);
            let scrub = open * saturate(a.a * 4.0 + tuft * 1.6 - 3.4 + 0.9 * wild) * (0.18 + 0.33 * wild) * (1.0 - bare);
            s.albedo *= 1.0 - scrub * vec3f(0.80, 0.42, 0.62);
            dry -= scrub * 0.3;
        } else {
            // Gardens and lawns: a quieter green, worn in smaller places.
            let lawn = saturate(min(town * 20.0 - 4.8, 3.3 - town * 7.1));
            dry += lawn * ((a.a - far.g) * 0.28 - 0.10);
            tint = vec3f(0.04, 0.03, 0.14) * lawn;
            bare = max(bare, lawn * saturate(a.g * 4.4 + a.a * 2.7 - 4.3) * 0.9);
            // Between small houses grass holds on in patches.
            let grass = saturate(town * 7.1 - 2.3) * saturate(a.r * 3.2 + far.g * 2.1 + a.a * 1.8 - 2.75);
            s.albedo = mix(s.albedo, vec3f(0.128, 0.160, 0.054), grass * 0.85);
            bare *= 1.0 - 0.7 * grass;
        }
        // Strips and islands in the road are kept, so they are greener and less worn.
        if (verge) { dry -= 0.10; bare *= 0.4; }
        s.albedo *= select(vec3f(1.0), vec3f(0.80, 0.96, 0.94), verge) * (mix(vec3f(0.56, 0.68, 0.66), vec3f(1.08, 0.97, 0.94), saturate(dry * 3.6 - 1.6)) + tint);
        bare = saturate(bare + (0.5 - tuft) * 1.3 * near * bare);
        var earth = 0.80 + 0.3 * a.g;
        // A dozen metres around a field the plough has turned the soil, in its rows. Strips and islands keep another measure there.
        if (i.uv.x > 26.0 && !verge) {
            let soil = saturate((i.uv.x + (a.a - 0.5) * 16.0 - 27.0) * 0.11) * (0.75 + 0.15 * sin(i.uv.y * 4.4 + (a.g - 0.5) * 1.5) * (1.0 - smoothstep(0.08, 0.25, foot)));
            bare = max(bare, soil);
            earth -= 0.34 * soil;
        }
        s.albedo = mix(s.albedo, red * earth, bare * 0.58);
        s.albedo *= (0.60 + tuft * 0.62 * (1.0 - bare * 0.65) + 0.20 * bare + a.g * 0.22 + (grain - 0.5) * 0.75) * (1.0 + vec3f(0.14, 0.06, 0.0) * saturate(tuft * 2.5 - 1.4));
        // Footpaths: two sets of lines far apart, bent by a slow pattern so that they wind, meet and never close to a ring.
        if (town < 0.7 && foot < 1.6 && i.p.z > 1.2 && !verge) {
            let bend = hills(p / 105.0 + 7.3) * vec3f(72.0, 0.69, 0.69);
            let along = vec2f(p.x * 0.83 + p.y * 0.56, p.y * 0.91 - p.x * 0.41) + vec2f(bend.x, -bend.x) + (far.a - 0.5) * 60.0;
            let gone = abs(fract(along / vec2f(290.0, 430.0)) - 0.5) * vec2f(290.0, 430.0);
            // How fast each set climbs here turns that into metres.
            let off = min(gone.x / length(vec2f(0.83, 0.56) + bend.yz), gone.y / length(vec2f(-0.41, 0.91) - bend.yz)) + (a.a - 0.5) * 1.2;
            let path = (1.0 - smoothstep(0.45, 0.95 + foot, off + (tuft - 0.5) * 0.5)) * (1.0 - smoothstep(0.7, 1.6, foot));
            s.albedo = mix(s.albedo, red * (1.10 + 0.35 * (grain - 0.5)), path * 0.85);
        }
        // Rock on steep banks.
        if (s.n.z < 0.90 && town < 0.25) {
            let strata = broad(vec2f((p.x + p.y) * 0.3, i.p.z * 3.0 + a.a * 2.0), 29.0, lod + 1.1).g;
            s.albedo = mix(s.albedo, vec3f(0.27, 0.18, 0.12) * (0.55 + 0.9 * strata), smoothstep(0.90, 0.80, s.n.z) * (1.0 - smoothstep(0.02, 0.25, town)) * 0.75);
        }
    }
    if (core > 0.0) {
        // The middle of a town is paved. Here and there, more so towards its edge, a slab is gone and soil and weeds come through.
        let seen = 1.0 - smoothstep(0.5, 2.0, foot);
        var stone = srgb(vec3f(0.49, 0.475, 0.45)) * (0.78 + a.a * 0.28 + a.b * 0.10) * (1.0 + (grain - 0.5) * 0.4);
        var k = a.r * 0.47 + a.g * 0.27 + a.a * 0.14 + (tuft - 0.5) * 0.16 * near + core * 0.05;
        if (seen > 0.0) {
            let slab = abs(fract(p * 0.2) - 0.5);
            let away = (0.5 - max(slab.x, slab.y)) * 5.0;
            let seam = saturate(1.0 - away / (0.05 + foot)) * seen;
            stone *= (1.0 + (hash21(floor(p * 0.2)) - 0.5) * 0.16 * seen) * (1.0 - seam * 0.35);
            // Weeds root in the joints, and dust gathers beside them.
            let worn = smoothstep(0.42, 0.66, a.b * 0.6 + a.g * 0.4) * near;
            stone = mix(stone, vec3f(0.20, 0.160, 0.115), saturate(1.0 - away * 1.6 + (tuft - 0.5) * 1.2) * worn * 0.30);
            stone = mix(stone, srgb(vec3f(0.31, 0.33, 0.22)), saturate(1.0 - away / (0.10 + 0.22 * tuft + foot)) * worn * smoothstep(0.35, 0.65, tuft) * 0.75);
            k += (saturate(away * 0.8) - 0.6) * 0.05 * seen;
        }
        let paved = smoothstep(0.300, 0.330, k);
        if (paved < 1.0) {
            let weeds = mix(srgb(vec3f(0.385, 0.385, 0.285)) * (0.6 + 0.65 * tuft + (grain - 0.5) * 0.4), srgb(vec3f(0.52, 0.44, 0.36)) * (0.85 + 0.3 * grain), smoothstep(0.24, 0.31, k));
            stone = mix(weeds, stone, paved * 0.88 + 0.12);
        }
        s.albedo = mix(s.albedo, stone, core * 0.94);
        s.gloss = wet * 0.7 * core * paved * smoothstep(0.52, 0.60, a.b * 0.6 + a.g * 0.4);
    }
    // Wet sand at the water's edge.
    if (i.p.z < 1.0) {
        let shore = 1.0 - smoothstep(0.05, 0.75, i.p.z + (a.a - 0.5) * 0.5);
        s.albedo *= 1.0 - 0.45 * shore;
        s.gloss = max(s.gloss, shore * 0.35);
    }
    // Dim light deepens colours, red ones most. Under a red sky earth would glow and grass turn brown.
    s.albedo *= (1.0 + vec3f(-0.15, 0.03, 0.10) * G.jitter.w) * (1.0 - wet * 0.3);
    if (G.misc.y > 0.0) {
        let z = textureSampleLevel(zone_tex, clampy, p / 6000.0 + 0.5, 0.0);
        s.albedo = mix(s.albedo, srgb(z.rgb), z.a * G.misc.y);
    }
    return s;
}
// Stone, concrete and paving on props and models: one read, for these are small.
fn fine_thing(i: VOut, dist: f32) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    let a = broad(i.p.xy + i.p.zz * 0.7, 9.0, log2(dist * G.fine.y));
    let wet = G.ground.w;
    s.albedo = srgb(i.col.rgb) * (0.80 + a.r * 0.36) * (1.0 - wet * 0.3);
    s.gloss = wet * 0.25;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    return s;
}

// Everything else, and the ground without its fine parts.
fn plain_ground(i: VOut, dist: f32) -> Surf {
    var s: Surf;
    s.n = normalize(i.n);
    s.albedo = srgb(i.col.rgb);
    s.gloss = 0.0;
    s.metal = 0.0;
    s.glow = vec3f(0.0);
    let night = G.sun_col.w;
    let wet = G.ground.w;
    // Paint, metal, glass and lamps need no patterns.
    var a = vec4f(0.0);
    var b = vec4f(0.0);
    var fine = 0.0;
    if (i.mat <= 5u || i.mat == 18u) { a = nz(i.p.xy, 9.0); }
    if (i.mat <= 5u) {
        b = nz(i.p.xy, 97.0);
        fine = nz(i.p.xy, 1.7).r;
    }
    let close = 1.0 - smoothstep(40.0, 160.0, dist);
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
    return s;
}
// Overlays read best on a paler, greyer city.
fn paled(c: vec3f) -> vec3f { return mix(c, vec3f(dot(c, vec3f(0.3, 0.55, 0.15)) * 0.6 + 0.06), G.misc.x * 0.7); }
// What is built into the map: `fs` near the camera and without fine parts, `fs_far` for pieces of the map far away.
@fragment fn fs(i: VOut) -> @location(0) vec4f {
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    var s: Surf;
    if (G.fine.x < 0.5) {
        s = plain_ground(i, dist);
        if (G.misc.x > 0.0 && i.mat != 9u) { s.albedo = paled(s.albedo); }
        return vec4f(light(i.p, s), 1.0);
    }
    if (i.mat <= 5u) { s = fine_ground(i, to, dist, false); } else { s = plain_ground(i, dist); }
    if (G.misc.x > 0.0 && i.mat != 9u) { s.albedo = paled(s.albedo); }
    return vec4f(light_fine(to, dist, s), 1.0);
}
@fragment fn fs_far(i: VOut) -> @location(0) vec4f {
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    var s: Surf;
    if (i.mat <= 5u) { s = fine_ground(i, to, dist, true); } else { s = plain_ground(i, dist); }
    if (G.misc.x > 0.0 && i.mat != 9u) { s.albedo = paled(s.albedo); }
    return vec4f(light_fine(to, dist, s), 1.0);
}
// Vehicles, people, trees and props.
@fragment fn fs_thing(i: VOut) -> @location(0) vec4f {
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    var s: Surf;
    if (G.fine.x > 0.5 && i.mat <= 5u) { s = fine_thing(i, dist); } else { s = plain_ground(i, dist); }
    if (G.misc.x > 0.0 && i.mat != 9u) { s.albedo = paled(s.albedo); }
    if (G.fine.x < 0.5) { return vec4f(light(i.p, s), 1.0); }
    return vec4f(light_fine(to, dist, s), 1.0);
}
