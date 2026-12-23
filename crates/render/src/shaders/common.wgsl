struct Globals {
    view_proj: mat4x4f,
    inv_view_proj: mat4x4f,
    prev_view_proj: mat4x4f,
    still_view_proj: mat4x4f,
    shadow: array<mat4x4f, 2>,
    cam: vec4f,       // position, time in seconds
    sun: vec4f,       // direction to the light, strength
    sun_col: vec4f,   // colour, night 0..1
    zenith: vec4f,    // colour, cloud cover
    horizon: vec4f,   // colour, fog density
    ground: vec4f,    // bounce colour, wetness
    screen: vec4f,    // internal size and its inverse
    jitter: vec4f,    // this frame's offset in internal pixels, output size
    misc: vec4f,      // overlay strength, area overlay strength, shadow reach near, far
    look: vec4f,      // forward, rain
    fine: vec4f,      // 1 with the fine parts of surfaces, reach, how low the sun is
};
@group(0) @binding(0) var<uniform> G: Globals;
@group(0) @binding(1) var noise_tex: texture_2d<f32>;
@group(0) @binding(2) var wrap: sampler;
@group(0) @binding(3) var clampy: sampler;
@group(0) @binding(4) var zone_tex: texture_2d<f32>;
@group(0) @binding(5) var<storage, read> lane_col: array<u32>;
@group(0) @binding(6) var grit_tex: texture_2d<f32>;
@group(1) @binding(0) var shadow_tex: texture_depth_2d_array;
@group(1) @binding(1) var shadow_cmp: sampler_comparison;

fn srgb(c: vec3f) -> vec3f { return c * c * (c * 0.305 + 0.695); }

fn sky(d: vec3f) -> vec3f {
    let up = max(d.z, 0.0);
    var c = mix(G.horizon.rgb, G.zenith.rgb, 1.0 - exp(-up * 3.6));
    let s = max(dot(d, G.sun.xyz), 0.0);
    let night = G.sun_col.w;
    c += G.sun_col.rgb * (pow(s, 6.0) * 0.05 + pow(s, 64.0) * 0.12) * (1.0 - night * 0.8);
    // A low sun lights the haze on its side of the sky.
    c *= mix(vec3f(1.0), vec3f(1.45, 0.88, 0.42), G.fine.z * (0.25 + 0.75 * s * s * s) * exp(-up * 3.2) * 0.9);
    return c;
}
fn shadow_at(p: vec3f, n: vec3f, dist: f32) -> f32 {
    var layer = 0;
    if (dist > G.misc.z) { layer = 1; }
    if (dist > G.misc.w) { return 1.0; }
    let lift = select(0.05, 0.55, layer == 1) * (1.6 - clamp(dot(n, G.sun.xyz), 0.0, 1.0));
    let q = G.shadow[layer] * vec4f(p + n * lift, 1.0);
    let uv = q.xy * vec2f(0.5, -0.5) + 0.5;
    if (any(uv < vec2f(0.002)) || any(uv > vec2f(0.998)) || q.z <= 0.0 || q.z >= 1.0) {
        return 1.0;
    }
    var t = 1.0 / f32(textureDimensions(shadow_tex).x);
    var s = 0.0;
    if (G.fine.x > 0.5) {
        // One tap more in the middle allows a wider, softer edge.
        s = textureSampleCompareLevel(shadow_tex, shadow_cmp, uv, layer, q.z);
        t *= select(1.75, 1.35, layer == 1);
    }
    // Four taps in a turned square; the temporal filter smooths the rest.
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.9, 0.4) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.4, 0.9) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.9, -0.4) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.4, -0.9) * t, layer, q.z);
    let fade = smoothstep(G.misc.w * 0.8, G.misc.w, dist);
    return mix(s / (4.0 + G.fine.x), 1.0, fade);
}
struct Surf { albedo: vec3f, n: vec3f, gloss: f32, metal: f32, glow: vec3f };
fn light(p: vec3f, s: Surf) -> vec3f {
    let to = G.cam.xyz - p;
    let dist = length(to);
    let v = to / dist;
    let ndl = max(dot(s.n, G.sun.xyz), 0.0);
    var sh = 1.0;
    if (ndl > 0.0) { sh = shadow_at(p, s.n, dist); }
    let up = s.n.z * 0.5 + 0.5;
    var amb = mix(G.ground.rgb, mix(G.horizon.rgb, G.zenith.rgb, 0.55), up);
    // Shade is lit by the whole street and not only by blue sky.
    amb = mix(amb, vec3f(dot(amb, vec3f(0.35, 0.45, 0.20))) * vec3f(1.12, 1.03, 0.98), 0.42 * G.fine.x * (1.0 - G.sun_col.w));
    var c = s.albedo * (amb + G.sun_col.rgb * G.sun.w * ndl * sh) * (1.0 - s.metal * 0.5);
    if (s.gloss > 0.01) {
        let r = reflect(-v, s.n);
        let f = 0.04 + 0.5 * s.metal + (0.96 - 0.5 * s.metal) * pow(1.0 - max(dot(v, s.n), 0.0), 5.0);
        let h = normalize(v + G.sun.xyz);
        let spec = pow(max(dot(s.n, h), 0.0), 16.0 + s.gloss * 240.0) * (0.3 + s.gloss * 2.2);
        c += (mirror(r) * s.gloss + G.sun_col.rgb * G.sun.w * spec * sh * ndl) * f;
    }
    c += s.glow;
    return haze(p, c);
}
// What a shiny thing mirrors: the sky, or the street below it.
fn mirror(r: vec3f) -> vec3f {
    if (G.fine.x < 0.5) { return sky(vec3f(r.xy, abs(r.z))); }
    let street = G.ground.rgb * 0.16 + G.horizon.rgb * 0.24 + G.zenith.rgb * 0.08;
    return mix(street, sky(vec3f(r.xy, max(r.z, 0.0))), smoothstep(-0.16, 0.10, r.z));
}
// Patterns for near by, repeating every `s` metres. `foot` is how much ground a pixel covers. Safe inside any branch.
fn grit(p: vec2f, s: f32, foot: f32) -> vec4f { return textureSampleLevel(grit_tex, wrap, p / s, log2(foot * 512.0 / s)); }
// Seen at a slant a pixel is longer than it is wide. A little is taken off its length, so that streets do not blur.
fn foot_of(p: vec3f) -> f32 {
    let a = length(dpdx(p));
    let b = length(dpdy(p));
    return max(pow(max(a, b), 0.62) * pow(min(a, b), 0.38), 1e-4);
}
fn broad(p: vec2f, s: f32, foot: f32) -> vec4f { return textureSampleLevel(noise_tex, wrap, p / s, log2(foot * 512.0 / s)); }
// The share of light that comes through the air from a point.
fn clear_air(p: vec3f, dist: f32) -> vec3f {
    let lo = max(min(p.z, G.cam.z), 0.0);
    let climb = max(abs(p.z - G.cam.z), 1.0) / 700.0;
    let air = dist * (G.horizon.w + 0.00005) * exp(-lo / 700.0) * (1.0 - exp(-climb)) / climb;
    return exp(-air * mix(vec3f(0.80, 1.0, 1.30), vec3f(1.0), smoothstep(0.0002, 0.0012, G.horizon.w)));
}
fn haze(p: vec3f, c: vec3f) -> vec3f {
    let to = p - G.cam.xyz;
    let dist = length(to);
    if (G.fine.x > 0.5) {
        // Air thins out with height, so a high camera sees clearly down and the distance still fades. Blue goes first.
        let d = to / max(dist, 0.01);
        return mix(c, sky(vec3f(d.xy, max(d.z, 0.02))), 1.0 - clear_air(p, dist));
    }
    // Thicker near the ground.
    let k = 1.0 - exp(-dist * G.horizon.w * exp(-max(p.z, 0.0) * 0.004));
    let d = to / max(dist, 0.01);
    return mix(c, sky(vec3f(d.xy, max(d.z, 0.02))), clamp(k, 0.0, 1.0));
}
fn hash21(p: vec2f) -> f32 {
    var q = fract(p * vec2f(0.1031, 0.1130));
    q += dot(q, q.yx + 33.33);
    return fract((q.x + q.y) * q.x * 7.31);
}
