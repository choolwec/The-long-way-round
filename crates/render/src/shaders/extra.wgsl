// Sky, water, pools of light, overlays and drawn lines.
struct SkyOut { @builtin(position) clip: vec4f, @location(0) ndc: vec2f };
@vertex fn vs_sky(@builtin(vertex_index) k: u32) -> SkyOut {
    var o: SkyOut;
    let p = vec2f(f32((k << 1u) & 2u), f32(k & 2u)) * 2.0 - 1.0;
    o.clip = vec4f(p, 0.0, 1.0);
    o.ndc = p;
    return o;
}
// Heaps of cloud with a bright side and a grey foot, and thin streaks high above them.
fn clouds(sky_col: vec3f, d: vec3f) -> vec3f {
    let rise = smoothstep(0.02, 0.18, d.z);
    if (rise <= 0.0) { return sky_col; }
    var c = sky_col;
    let night = G.sun_col.w;
    let cover = G.zenith.w;
    let t = G.cam.w * 0.0012;
    let q = d.xy / (d.z + 0.10);
    let high = textureSampleLevel(noise_tex, wrap, vec2f(q.x * 0.8 + q.y * 0.6, q.y * 0.8 - q.x * 0.6) * vec2f(0.05, 0.19) + t * 0.5, 0.0).g;
    let sun = G.sun_col.rgb * mix(1.0, 0.25, night);
    c = mix(c, G.horizon.rgb * 0.75 + sun * 0.30 * (1.0 - cover), smoothstep(0.50, 0.92, high) * 0.42 * rise * (1.0 - night * 0.7));
    let big = textureSampleLevel(noise_tex, wrap, q * 0.055 + t, 1.0).r * 0.72;
    let edge = 0.60 - cover * 0.42;
    var k = 0.0;
    // The smaller heaps can only add 0.28, so clear sky needs no more reads.
    if (big + 0.28 > edge) {
        let n = big + textureSampleLevel(noise_tex, wrap, q * 0.21 - t * 0.4, 1.0).b * 0.28;
        k = smoothstep(edge, 0.74 - cover * 0.26, n) * rise;
        if (k > 0.0) {
            // Thickness towards the sun decides how bright this side is.
            let on = textureSampleLevel(noise_tex, wrap, (q + normalize(G.sun.xy + 1e-4) * 0.55) * 0.055 + t, 1.0).r * 0.72;
            let side = clamp(0.62 + (big - on) * 4.0 - smoothstep(0.66, 0.95, n) * 0.45, 0.0, 1.0);
            let lit = mix(G.horizon.rgb * 0.62 + G.zenith.rgb * 0.12, G.horizon.rgb * 0.62 + sun * (0.62 - 0.45 * cover), side);
            c = mix(c, lit, k * mix(0.94, 0.80, cover));
        }
    }
    if (night > 0.0) { c += vec3f(0.5) * step(0.9975, hash21(floor(d.xy / (d.z + 0.4) * 260.0))) * night * night * (1.0 - k) * (1.0 - cover) * (1.0 - G.jitter.w); }
    return c;
}
@fragment fn fs_sky(i: SkyOut) -> @location(0) vec4f {
    let a = G.inv_view_proj * vec4f(i.ndc, 0.5, 1.0);
    let d = normalize(a.xyz / a.w - G.cam.xyz);
    var c = sky(d);
    let night = G.sun_col.w;
    let disc = smoothstep(0.99985, 0.99993, dot(d, G.sun.xyz));
    c += mix(vec3f(30.0, 26.0, 20.0), vec3f(1.6, 1.7, 1.9), night) * disc * (1.0 - G.zenith.w * 0.8) * mix(vec3f(1.0), vec3f(0.20, 0.105, 0.035), G.fine.z);
    let halo = smoothstep(0.97, 1.0, dot(d, G.sun.xyz));
    c += vec3f(0.95, 0.50, 0.16) * (G.fine.z * halo * halo * 0.8);
    if (d.z > 0.0 && G.fine.x > 0.5) {
        c = clouds(c, d);
    } else if (d.z > 0.0) {
        // Two sheets of cloud.
        let q = d.xy / (d.z + 0.12);
        let t = G.cam.w * 0.0016;
        let n = textureSampleLevel(noise_tex, wrap, q * 0.09 + t, 1.0).r * 0.6 + textureSampleLevel(noise_tex, wrap, q * 0.31 - t * 0.6, 1.0).g * 0.4;
        let k = smoothstep(0.62 - G.zenith.w * 0.4, 0.86 - G.zenith.w * 0.28, n) * smoothstep(0.02, 0.2, d.z);
        let lit = mix(G.horizon.rgb * 1.05, G.sun_col.rgb * 0.5 + G.zenith.rgb * 0.7, 0.5 - G.zenith.w * 0.25);
        c = mix(c, lit, k * 0.8);
        let star = step(0.9975, hash21(floor(d.xy / (d.z + 0.4) * 260.0)));
        c += vec3f(0.5) * star * night * night * (1.0 - k) * (1.0 - G.zenith.w);
    }
    return vec4f(c, 1.0);
}

struct WaterOut { @builtin(position) clip: vec4f, @location(0) p: vec3f, @location(1) depth: f32 };
@vertex fn vs_water(@location(0) pos: vec2f, @location(1) depth: f32) -> WaterOut {
    var o: WaterOut;
    o.p = vec3f(pos, 0.0);
    o.depth = depth;
    o.clip = G.view_proj * vec4f(o.p, 1.0);
    return o;
}
// Water with its fine parts: calm lanes and ruffled ones, small waves near by, a bed that shows through at the edge.
fn fine_water(i: WaterOut) -> vec4f {
    let t = G.cam.w;
    let p = i.p.xy;
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    let v = to / -dist;
    let lod = log2(foot_of(dist, v.z));
    let a = broad(p + vec2f(t * 0.37, t * 0.22), 31.0, lod);
    // Wind lies on the water in patches.
    let wind = broad(vec2f(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) + t * 0.32, 540.0, lod).rgb;
    let ruffled = smoothstep(0.36, 0.62, wind.r * 0.65 + wind.b * 0.35);
    let calm = clamp(v.z * 1.4, 0.15, 1.0) / (1.0 + dist * dist / 270400.0) * mix(0.30, 1.15, ruffled);
    var tilt = (a.rg - 0.5) * 0.24;
    let near = 1.0 - smoothstep(80.0, 180.0, dist);
    if (near > 0.0) {
        tilt += (broad(p.yx - vec2f(t * 0.19, -t * 0.12), 11.0, lod).gb - 0.5) * 0.13 * near;
        tilt += (broad(p * vec2f(1.0, 0.7) + vec2f(t * 0.35, t * 0.2), 3.3, lod).gb - 0.5) * 0.15 * near;
    }
    tilt *= calm;
    let n = normalize(vec3f(tilt, 1.0));
    let away = 1.0 - max(dot(v, n), 0.0);
    let f = 0.03 + 0.97 * away * away * away * away * away;
    let r = reflect(-v, n);
    // The bed is uneven, so the edge wanders.
    var depth = i.depth;
    if (i.depth < 6.0) { depth += (a.r - 0.5) * 0.9 * exp(-max(i.depth, 0.0) * 0.7); }
    let bed = srgb(vec3f(0.52, 0.47, 0.33));
    let silt = mix(srgb(vec3f(0.33, 0.43, 0.34)), srgb(vec3f(0.08, 0.215, 0.27)), smoothstep(0.6, 6.0, depth + (wind.g - 0.5) * 2.0));
    let deep = mix(bed, silt, smoothstep(0.0, 1.3, depth));
    let sh = shadow_at(i.p, vec3f(0.0, 0.0, 1.0), dist);
    let day = G.zenith.rgb * 0.6 + G.horizon.rgb * 0.3 + G.sun_col.rgb * G.sun.w * max(G.sun.z, 0.0) * 0.6 * sh;
    var c = deep * day * (1.0 + (a.g + a.b - 1.0) * 0.35 * (1.0 - smoothstep(200.0, 900.0, dist)));
    var above = near_sky(vec3f(r.xy, abs(r.z)));
    // Between a red horizon and a blue zenith the plain mean is purple. Real evening water goes from gold to steel instead.
    above += vec3f(-0.5, 1.0, -0.5) * max((above.r + above.b) * 0.47 - above.g, 0.0) * G.jitter.w;
    c = mix(c, above, f);
    let h = normalize(v + G.sun.xyz);
    // Glitter: wide and broken where the wind is, one clean mark where it is not.
    let facing = max(dot(n, h), 0.0);
    let wide = pow(facing, 60.0);
    let w2 = wide * wide;
    c += G.sun_col.rgb * G.sun.w * sh * (w2 * w2 * wide * 1.3 + wide * 0.10 * ruffled);
    var foam = 0.0;
    if (depth < 0.5) {
        let lap = 0.5 + 0.5 * sin(t * 0.7 + p.x * 0.05 + a.r * 9.0);
        foam = smoothstep(0.16 + 0.10 * lap, 0.02, abs(depth - 0.10 - 0.06 * lap)) * smoothstep(0.40, 0.62, a.b) * step(0.0, i.depth + 0.4);
        c = mix(c, vec3f(0.62) * (G.zenith.rgb + G.sun_col.rgb * G.sun.w * 0.55), foam * 0.42);
    }
    let alpha = clamp(0.10 + depth * 0.62, 0.0, 0.98);
    return vec4f(air_over(to, dist, c), max(max(alpha, foam * 0.4) * step(-0.5, i.depth), f * smoothstep(-0.2, 0.3, depth)));
}
@fragment fn fs_water(i: WaterOut) -> @location(0) vec4f {
    if (G.fine.x > 0.5) { return fine_water(i); }
    let t = G.cam.w;
    let a = textureSample(noise_tex, wrap, i.p.xy / 31.0 + vec2f(t * 0.012, t * 0.007)).rg;
    let b = textureSample(noise_tex, wrap, i.p.xy / 11.0 - vec2f(t * 0.017, -t * 0.011)).gb;
    let v = normalize(G.cam.xyz - i.p);
    // Far ripples are smaller than a pixel, so they are smoothed away rather than left to flicker.
    let calm = clamp(v.z * 1.4, 0.15, 1.0) / (1.0 + pow(distance(G.cam.xyz, i.p) / 520.0, 2.0));
    let n = normalize(vec3f((a - 0.5) * 0.2 * calm + (b - 0.5) * 0.12 * calm, 1.0));
    let f = 0.03 + 0.97 * pow(1.0 - max(dot(v, n), 0.0), 5.0);
    let r = reflect(-v, n);
    let deep = mix(srgb(vec3f(0.30, 0.42, 0.36)), srgb(vec3f(0.10, 0.24, 0.30)), clamp(i.depth / 5.0, 0.0, 1.0));
    let sh = shadow_at(i.p, vec3f(0.0, 0.0, 1.0), distance(G.cam.xyz, i.p));
    var c = deep * (G.zenith.rgb * 0.6 + G.horizon.rgb * 0.3 + G.sun_col.rgb * G.sun.w * max(G.sun.z, 0.0) * 0.6 * sh);
    c = mix(c, sky(vec3f(r.xy, abs(r.z))), f);
    let h = normalize(v + G.sun.xyz);
    c += G.sun_col.rgb * G.sun.w * pow(max(dot(n, h), 0.0), 300.0) * 1.2 * sh;
    let foam = smoothstep(0.35, 0.0, i.depth) * smoothstep(0.42, 0.7, a.r + 0.15 * sin(t * 0.8 + i.p.x * 0.05));
    c = mix(c, vec3f(0.7) * (G.zenith.rgb + G.sun_col.rgb * G.sun.w * 0.6), foam * 0.5);
    let alpha = clamp(0.35 + i.depth * 0.6, 0.0, 0.97);
    return vec4f(haze(i.p, c), max(alpha * step(-0.5, i.depth), f));
}

// Light on the ground, added to what is there.
struct GlowOut { @builtin(position) clip: vec4f, @location(0) q: vec2f, @location(1) col: vec4f, @location(2) p: vec3f, @location(3) @interpolate(flat) foot: vec3f };
@vertex fn vs_glow(@builtin(vertex_index) k: u32, @location(0) pos: vec3f, @location(1) dir: vec2f, @location(2) size: vec2f, @location(3) col: vec4f) -> GlowOut {
    var c = array<vec2f, 6>(vec2f(-1.0, -1.0), vec2f(1.0, -1.0), vec2f(1.0, 1.0), vec2f(-1.0, -1.0), vec2f(1.0, 1.0), vec2f(-1.0, 1.0));
    var o: GlowOut;
    o.q = c[k];
    let l = o.q * size;
    var p = pos + vec3f(l.x * dir.x - l.y * dir.y, l.x * dir.y + l.y * dir.x, 0.0);
    p += (G.cam.xyz - p) * 0.004;
    o.p = p;
    o.foot = pos;
    o.col = col;
    o.clip = G.view_proj * vec4f(p, 1.0);
    return o;
}
@fragment fn fs_glow(i: GlowOut) -> @location(0) vec4f {
    var k: f32;
    if (i.col.a > 0.5) {
        // Street lamp: a soft round pool.
        let r = length(i.q);
        k = pow(max(1.0 - r, 0.0), 1.6);
        if (G.fine.x > 0.5 && G.ground.w > 0.05) {
            // On a wet road the lamp itself is mirrored, drawn out towards the eye.
            let n = textureSampleLevel(noise_tex, wrap, i.p.xy / 3.1 + G.cam.w * 0.05, 1.0).rg - 0.5;
            let out = reflect(normalize(i.p - G.cam.xyz), normalize(vec3f(n * 0.05, 1.0)));
            let lamp = normalize(i.foot + vec3f(0.0, 0.0, 7.5) - i.p);
            let along = normalize(out.xy + 1e-4);
            let miss = vec2f(dot(lamp.xy, along) - length(out.xy), dot(lamp.xy, vec2f(-along.y, along.x)));
            k += G.ground.w * 2.6 * exp(-miss.x * miss.x * 14.0 - miss.y * miss.y * 420.0) * smoothstep(1.0, 0.75, r);
        }
    } else {
        // Head lamps: a cone from one end.
        let x = i.q.x * 0.5 + 0.5;
        let w = abs(i.q.y) / (0.22 + x * 0.6);
        k = smoothstep(1.0, 0.2, w) * smoothstep(0.0, 0.08, x) * pow(1.0 - x, 1.4);
    }
    let fade = exp(-distance(i.p, G.cam.xyz) * G.horizon.w);
    return vec4f(i.col.rgb * k * fade, 0.0);
}

struct LineOut { @builtin(position) clip: vec4f, @location(0) col: vec4f, @location(1) p: vec3f };
@vertex fn vs_lane(@location(0) pos: vec3f, @location(1) id: u32) -> LineOut {
    var o: LineOut;
    let c = unpack4x8unorm(lane_col[id]);
    o.col = vec4f(srgb(c.rgb), c.a);
    let p = pos + (G.cam.xyz - pos) * 0.003;
    o.p = p;
    o.clip = G.view_proj * vec4f(p, 1.0);
    if (c.a == 0.0) { o.clip = vec4f(0.0, 0.0, -1.0, 1.0); }
    return o;
}
@vertex fn vs_line(@location(0) pos: vec3f, @location(1) col: vec4f) -> LineOut {
    var o: LineOut;
    let p = pos + (G.cam.xyz - pos) * 0.004;
    o.p = p;
    o.col = vec4f(srgb(col.rgb), col.a);
    o.clip = G.view_proj * vec4f(p, 1.0);
    return o;
}
@fragment fn fs_line(i: LineOut) -> @location(0) vec4f {
    // Drawn colours keep their strength whatever the light.
    let k = 0.35 + 0.65 * (1.0 - G.sun_col.w * 0.6);
    return vec4f(i.col.rgb * k * 1.25, i.col.a);
}
@fragment fn fs_faint(i: LineOut) -> @location(0) vec4f {
    return vec4f(i.col.rgb * 0.9, i.col.a * 0.28);
}

// What use leaves on a road. The colour under it is multiplied, so sun and shade stay as they are.
struct WearIn { @location(0) pos: vec3f, @location(1) at: vec2i, @location(2) size: vec2i, @location(3) kind: vec4u };
struct WearOut {
    @builtin(position) clip: vec4f, @location(0) p: vec3f, @location(1) at: vec2f,
    @location(2) @interpolate(flat) size: vec2f, @location(3) @interpolate(flat) kind: vec4u,
};
@vertex fn vs_wear(v: WearIn) -> WearOut {
    var o: WearOut;
    let p = v.pos + (G.cam.xyz - v.pos) * 0.0022;
    o.p = v.pos;
    o.at = vec2f(v.at) * 0.01;
    o.size = vec2f(v.size) * 0.01;
    o.kind = v.kind;
    o.clip = G.view_proj * vec4f(p, 1.0);
    return o;
}
const DUST_ON_TAR = vec3f(2.9, 1.75, 1.05);
const DUST_ON_GRASS = vec3f(1.60, 1.08, 1.30);
const PAVED_GRASS = vec3f(0.98, 0.99, 1.32);
@fragment fn fs_wear(i: WearOut) -> @location(0) vec4f {
    let to = i.p - G.cam.xyz;
    let dist = length(to);
    let fade = (1.0 - smoothstep(120.0, 190.0, dist)) * f32(i.kind.z) / 255.0 * (1.0 - 0.6 * G.misc.x) * exp(-dist * G.horizon.w);
    if (fade <= 0.0) { return vec4f(1.0); }
    let foot = foot_of(dist, to.z / dist);
    let lod = log2(foot);
    let seed = f32(i.kind.y) / 255.0;
    let x = abs(i.at.x);
    let y = i.at.y;
    let dry = 1.0 - G.ground.w * 0.7;
    var k = vec3f(1.0);
    // One read for each kind of mark.
    switch (i.kind.x) {
        case 0u, 1u, 7u: {
            // Streaks run along the road.
            let s = textureSampleLevel(grit_tex, wrap, vec2f(i.at.x / 6.0 + seed, y / 60.0), lod + 6.415).b;
            let off = (x - 0.80) / 0.30;
            let track = exp(-off * off);
            var dark = track * (0.17 * (0.55 + 0.9 * s));
            if (i.kind.x == 0u) {
                // Queues drip oil and leave rubber.
                dark += track * 0.26 * exp(-y / 7.0) * (0.3 + s) + exp(-x * x * 9.0) * (0.05 + 0.42 * exp(-y / 11.0) * (0.30 + 1.0 * s));
            } else if (i.kind.x == 7u) {
                let bay = floor(y / 6.5);
                let c = vec2f(i.at.x * 0.9, (fract(y / 6.5) - 0.28 - 0.44 * step(0.5, hash21(vec2f(bay, seed)))) * 6.5);
                dark = 0.55 * smoothstep(0.75, 0.1, length(c) - (s - 0.5) * 0.9) * step(0.35, hash21(vec2f(bay + 0.5, seed * 7.0)));
            }
            k = vec3f(1.0 - min(dark, 0.62));
        }
        case 2u: {
            // Ruts pressed into a dirt road, with a low ridge and some grass between them.
            let n = broad(i.p.xy, 19.0, lod);
            let off = (abs(i.at.x + (n.b - 0.5) * 0.5) - 0.78) / 0.30;
            let rut = exp(-off * off);
            let edge = exp(-(abs(off) - 1.4) * (abs(off) - 1.4) * 3.0);
            k = vec3f(1.0) - vec3f(0.20, 0.23, 0.26) * rut * (0.2 + 1.3 * n.r) + 0.07 * edge * n.g;
            let m = max(x - 0.1, 0.0) * 2.4;
            k = mix(k, vec3f(0.55, 0.85, 0.55), smoothstep(0.50, 0.66, n.g * 0.6 + n.a * 0.4) * exp(-m * m) * 0.55);
        }
        case 3u: {
            // A mended place: newer tar inside a sealed joint.
            let g = grit(i.p.xy, 3.0, lod);
            let e = min(i.size.x - x, i.size.y - abs(y)) + (g.r - 0.5) * 0.05;
            let inside = smoothstep(0.0, 0.03 + foot, e);
            let joint = inside * (1.0 - smoothstep(0.05, 0.07 + foot, e)) * (1.0 - smoothstep(0.08, 0.3, foot));
            let tone = select(0.70 + 0.12 * seed, 1.16 + 0.15 * seed, seed > 0.68);
            k = vec3f(mix(1.0, tone * (0.94 + 0.12 * g.b), inside) * (1.0 - 0.35 * joint));
        }
        case 4u: {
            let r = length(i.at);
            let lid = 1.0 - smoothstep(0.33, 0.33 + foot + 0.01, r);
            let gap = lid * smoothstep(0.27 - foot, 0.29, r);
            let bars = step(0.5, fract(i.at.x * 13.0)) * step(0.5, fract(y * 13.0)) * (1.0 - smoothstep(0.02, 0.06, foot));
            k = vec3f(1.0) + lid * vec3f(0.12, 0.05, 0.0) * bars - vec3f(0.45) * gap - vec3f(0.12) * lid;
        }
        case 5u: {
            // Red earth between the road and the grass, thrown over the edge of the tar.
            let n = broad(i.p.xy, 17.0, lod);
            if (i.at.x > 0.0 && i.size.y > 0.5) {
                // Between offices the strip is trodden to grey dust.
                k = mix(vec3f(1.0), PAVED_GRASS * (0.80 + 0.40 * n.a), 0.55 + 0.40 * smoothstep(0.65, 0.35, n.r));
            } else if (i.at.x > 0.0) {
                let m = 1.0 - smoothstep(0.25, 1.9, i.at.x - 1.1 * i.size.x + (n.r - 0.5) * 2.6 + (n.a - 0.5) * 0.9);
                k = mix(vec3f(1.0), DUST_ON_GRASS * (0.86 + 0.28 * n.a), m * 0.68);
            } else {
                let m = smoothstep(-0.85, 0.05, i.at.x + (n.r - 0.5) * 1.3 + (n.a - 0.5) * 0.5) * dry;
                k = mix(vec3f(1.0), DUST_ON_TAR * (0.8 + 0.4 * n.a), m * 0.55 * (1.0 - i.size.x));
            }
        }
        default: {
            // Dust and leaves gather by the kerb.
            let g = grit(i.p.xy, 4.0, lod);
            let m = smoothstep(-0.8, 0.0, i.at.x + (g.b - 0.5) * 0.7 + (g.a - 0.5) * 0.3) * dry;
            k = mix(vec3f(1.0), mix(DUST_ON_TAR * 0.72, vec3f(0.62, 0.58, 0.5), step(0.72, g.a)), m * 0.42);
        }
    }
    return vec4f(mix(vec3f(1.0), k, fade), 1.0);
}

struct RainOut { @builtin(position) clip: vec4f, @location(0) k: f32 };
@vertex fn vs_rain(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> RainOut {
    // Streaks in a box that travels with the camera.
    let h = vec3f(hash21(vec2f(f32(i), 1.7)), hash21(vec2f(f32(i), 5.3)), hash21(vec2f(f32(i), 9.1)));
    let box = vec3f(60.0, 60.0, 34.0);
    let fall = vec3f(2.5, 1.0, -26.0);
    var p = h * box + fall * G.cam.w;
    let o = G.cam.xyz + G.look.xyz * 26.0;
    p = o + (fract((p - o) / box) - 0.5) * box;
    let side = normalize(cross(fall, p - G.cam.xyz));
    var c = array<vec2f, 6>(vec2f(-1.0, 0.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0), vec2f(-1.0, 0.0), vec2f(1.0, 1.0), vec2f(-1.0, 1.0));
    let q = c[v];
    var out: RainOut;
    out.clip = G.view_proj * vec4f(p + side * q.x * 0.012 - fall * q.y * 0.03, 1.0);
    // Drops right before the lens would be broad bars.
    out.k = 0.16 * G.look.w * smoothstep(4.0, 11.0, distance(p, G.cam.xyz));
    return out;
}
@fragment fn fs_rain(i: RainOut) -> @location(0) vec4f {
    return vec4f(G.horizon.rgb * 1.1 + 0.05, i.k);
}
