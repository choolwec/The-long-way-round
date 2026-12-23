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
    jitter: vec4f,    // this frame's offset in internal pixels, 0 after a cut, how red the sky is
    misc: vec4f,      // overlay strength, area overlay strength, shadow reach near, far
    look: vec4f,      // forward, rain
    fine: vec4f,      // 1 with the fine parts of surfaces, width of a pixel at one metre, how low the sun is, 0 in fog and 1 in clear air
    shade: array<vec4f, 2>, // light from below and from above with the fine parts, density of the air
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
    let fade = smoothstep(G.misc.w * 0.8, G.misc.w, dist);
    if (G.fine.x > 0.5) {
        // Far off an edge is hardly wider than a pixel, and two taps are enough.
        t *= select(1.5, 0.75, layer == 1);
        s = textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.9, 0.4) * t, layer, q.z);
        s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.9, -0.4) * t, layer, q.z);
        if (layer == 0) {
            s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.4, 0.9) * t, layer, q.z);
            s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.4, -0.9) * t, layer, q.z);
            s *= 0.5;
        }
        return mix(s * 0.5, 1.0, fade);
    }
    // Four taps in a turned square; the temporal filter smooths the rest.
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.9, 0.4) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.4, 0.9) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(0.9, -0.4) * t, layer, q.z);
    s += textureSampleCompareLevel(shadow_tex, shadow_cmp, uv + vec2f(-0.4, -0.9) * t, layer, q.z);
    return mix(s / 4.0, 1.0, fade);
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
    let amb = mix(G.ground.rgb, mix(G.horizon.rgb, G.zenith.rgb, 0.55), up);
    var c = s.albedo * (amb + G.sun_col.rgb * G.sun.w * ndl * sh) * (1.0 - s.metal * 0.5);
    if (s.gloss > 0.01) {
        let r = reflect(-v, s.n);
        let f = 0.04 + 0.5 * s.metal + (0.96 - 0.5 * s.metal) * pow(1.0 - max(dot(v, s.n), 0.0), 5.0);
        let h = normalize(v + G.sun.xyz);
        let spec = pow(max(dot(s.n, h), 0.0), 16.0 + s.gloss * 240.0) * (0.3 + s.gloss * 2.2);
        c += (sky(vec3f(r.xy, abs(r.z))) * s.gloss + G.sun_col.rgb * G.sun.w * spec * sh * ndl) * f;
    }
    c += s.glow;
    return haze(p, c);
}
// The same for surfaces with their fine parts. `to` leads from the camera to the point.
fn light_fine(to: vec3f, dist: f32, s: Surf) -> vec3f {
    let d = to / dist;
    let ndl = max(dot(s.n, G.sun.xyz), 0.0);
    var sun = 0.0;
    // The point is put together again from `d`, so that nobody has to keep it in registers all the way to here.
    if (ndl > 0.0) { sun = ndl * G.sun.w * shadow_at(G.cam.xyz + d * dist, s.n, dist); }
    var c = s.albedo * (mix(G.shade[0].rgb, G.shade[1].rgb, s.n.z * 0.5 + 0.5) + G.sun_col.rgb * sun) * (1.0 - s.metal * 0.5);
    if (s.gloss > 0.01) {
        let nv = max(-dot(d, s.n), 0.0);
        let k = (1.0 - nv) * (1.0 - nv);
        let f = 0.04 + 0.5 * s.metal + (0.96 - 0.5 * s.metal) * k * k * (1.0 - nv);
        var g = mirror(reflect(d, s.n)) * s.gloss;
        if (sun > 0.0) { g += G.sun_col.rgb * (sun * pow(max(dot(s.n, normalize(G.sun.xyz - d)), 0.0), 16.0 + s.gloss * 240.0) * (0.3 + s.gloss * 2.2)); }
        c += g * f;
    }
    return air_over(to, dist, c + s.glow);
}
// The colours of `sky` for mirrors, with products in place of its powers.
fn near_sky(d: vec3f) -> vec3f {
    let low = exp(max(d.z, 0.0) * -3.6);
    let s = max(dot(d, G.sun.xyz), 0.0);
    let s2 = s * s;
    let s4 = s2 * s2;
    let s8 = s4 * s4;
    let s16 = s8 * s8;
    let s32 = s16 * s16;
    var c = mix(G.zenith.rgb, G.horizon.rgb, low) + G.sun_col.rgb * (s4 * s2 * 0.05 + s32 * s32 * 0.12) * (1.0 - G.sun_col.w * 0.8);
    if (G.fine.z > 0.0) { c *= 1.0 + vec3f(0.45, -0.12, -0.58) * (G.fine.z * (0.25 + 0.75 * s2 * s) * low * 0.9); }
    return c;
}
// What a shiny thing mirrors: the sky, or the street below it.
fn mirror(r: vec3f) -> vec3f {
    let street = G.ground.rgb * 0.16 + G.horizon.rgb * 0.24 + G.zenith.rgb * 0.08;
    return mix(street, near_sky(vec3f(r.xy, max(r.z, 0.0))), smoothstep(-0.16, 0.10, r.z));
}
// Patterns repeating every `s` metres. `lod` is log2 of how much ground a pixel covers. Safe inside any branch.
fn grit(p: vec2f, s: f32, lod: f32) -> vec4f { return textureSampleLevel(grit_tex, wrap, p / s, lod + log2(512.0 / s)); }
fn broad(p: vec2f, s: f32, lod: f32) -> vec4f { return textureSampleLevel(noise_tex, wrap, p / s, lod + log2(512.0 / s)); }
// Metres to a pixel. Seen at a slant a pixel is longer than it is wide; a little is taken off its length, so that streets do
// not blur. `c` is the cosine between the surface and the view.
fn foot_of(dist: f32, c: f32) -> f32 { return dist * G.fine.y * inverseSqrt(max(abs(c), 0.02)) * 1.1; }
// Air over a colour, near or far. It thins out with height, so a high camera sees clearly down and the distance still fades.
// The same colours as `sky`, without its powers.
fn air_over(to: vec3f, dist: f32, c: vec3f) -> vec3f {
    let climb = abs(to.z) / 700.0;
    let air = dist * G.shade[0].w / (1.0 + climb * (0.5 + 0.083 * climb));
    // Blue goes first, but fog is grey. Close enough to a power for each colour.
    let e = exp(-air);
    let thin = air * G.fine.w;
    let through = vec3f(e * (1.0 + thin * 0.2), e, e / (1.0 + thin * 0.3));
    let low = exp(max(to.z / dist, 0.02) * -3.6);
    let s = max(dot(to, G.sun.xyz) / dist, 0.0);
    let s2 = s * s;
    let s6 = s2 * s2 * s2;
    var far = mix(G.zenith.rgb, G.horizon.rgb, low) + G.shade[1].w * s6 * G.sun_col.rgb;
    if (G.fine.z > 0.0) { far *= 1.0 + vec3f(0.45, -0.12, -0.58) * (G.fine.z * (0.25 + 0.75 * s2 * s) * low * 0.9); }
    return mix(far, c, through);
}
fn haze(p: vec3f, c: vec3f) -> vec3f {
    let to = p - G.cam.xyz;
    let dist = length(to);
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
