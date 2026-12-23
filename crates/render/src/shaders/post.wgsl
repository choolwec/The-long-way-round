@group(1) @binding(0) var t_scene: texture_2d<f32>;
@group(1) @binding(1) var t_depth: texture_depth_2d;
@group(1) @binding(2) var t_other: texture_2d<f32>;   // history, or occlusion
struct Full { @builtin(position) clip: vec4f, @location(0) uv: vec2f };
@vertex fn vs_full(@builtin(vertex_index) k: u32) -> Full {
    var o: Full;
    let p = vec2f(f32((k << 1u) & 2u), f32(k & 2u));
    o.uv = vec2f(p.x, 1.0 - p.y);
    o.clip = vec4f(p * 2.0 - 1.0, 0.0, 1.0);
    return o;
}
fn world_at(uv: vec2f, d: f32) -> vec3f {
    let q = G.inv_view_proj * vec4f(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0, d, 1.0);
    return q.xyz / q.w;
}
fn depth_at(uv: vec2f) -> f32 {
    let s = vec2f(textureDimensions(t_depth));
    return textureLoad(t_depth, vec2i(clamp(uv * s, vec2f(0.0), s - 1.0)), 0);
}
// Where the surface at a pixel is, using that pixel's own middle.
fn surface_at(px: vec2i) -> vec3f {
    let s = vec2i(textureDimensions(t_depth));
    let q = clamp(px, vec2i(0), s - 1);
    return world_at((vec2f(q) + 0.5) / vec2f(s), max(textureLoad(t_depth, q, 0), 1e-7));
}
// Ambient occlusion at half size.
@fragment fn fs_ao(i: Full) -> @location(0) vec4f {
    let at = vec2i(i.clip.xy) * 2;
    if (textureLoad(t_depth, min(at, vec2i(textureDimensions(t_depth)) - 1), 0) <= 0.0) { return vec4f(1.0); }
    let p = surface_at(at);
    let dist = distance(p, G.cam.xyz);
    let dx = surface_at(at + vec2i(2, 0)) - p;
    let dx2 = p - surface_at(at - vec2i(2, 0));
    let dy = surface_at(at + vec2i(0, 2)) - p;
    let dy2 = p - surface_at(at - vec2i(0, 2));
    let ex = select(dx, dx2, dot(dx2, dx2) < dot(dx, dx));
    let ey = select(dy, dy2, dot(dy2, dy2) < dot(dy, dy));
    let n = normalize(cross(ey, ex));
    // Reach in metres grows with distance so far streets still darken between buildings.
    let reach = clamp(dist * 0.035, 0.8, 9.0);
    let r = reach / dist * 1.2;
    // Sixteen turns in a 4 x 4 tile, which the blur evens out exactly.
    let tile = vec2u(i.clip.xy) & vec2u(3u);
    let order = (tile.x * 5u + tile.y * 7u + tile.x * tile.y * 2u) & 15u;
    let turn = (f32(order) / 16.0 + G.jitter.x) * 6.283;
    var occ = 0.0;
    for (var k = 0; k < 8; k++) {
        let a = turn + f32(k) * 2.4;
        let l = r * (f32(k) + 0.6) / 8.0;
        let q = surface_at(at + vec2i(round(vec2f(cos(a), sin(a)) * l * G.screen.y))) - p;
        let m = length(q);
        occ += max(dot(q / max(m, 1e-3), n) - 0.09, 0.0) * (1.0 - smoothstep(reach * 0.6, reach * 1.6, m));
    }
    return vec4f(clamp(1.0 - occ * 0.27, 0.0, 1.0));
}
// Reversible squeeze so bright pixels do not dominate the average.
fn squeeze(c: vec3f) -> vec3f { return c / (1.0 + max(c.r, max(c.g, c.b))); }
fn spread(c: vec3f) -> vec3f { return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-3); }
// The remembered picture has ten bits a colour, so it is kept squeezed and as a root, which spends the steps where the eye sees them.
fn unpack(c: vec3f) -> vec3f { return c * c; }
// Joins this frame with the past at full size.
@fragment fn fs_resolve(i: Full) -> @location(0) vec4f {
    let size = G.screen.xy;
    let pos = i.uv * size + G.jitter.xy * vec2f(1.0, -1.0);
    var lo = vec3f(1e9);
    var hi = vec3f(-1e9);
    var sum = vec3f(0.0);
    var near = 0.0;
    let c0 = floor(pos);
    // The weight of a sample falls off alike across and down, so six numbers do for all nine.
    let dx = vec3f(-0.5, 0.5, 1.5) - (pos.x - c0.x);
    let dy = vec3f(-0.5, 0.5, 1.5) - (pos.y - c0.y);
    var wx = exp(dx * dx * -2.2);
    var wy = exp(dy * dy * -2.2);
    wx /= wx.x + wx.y + wx.z;
    wy /= wy.x + wy.y + wy.z;
    let last = vec2i(size) - 1;
    for (var y = 0; y <= 2; y++) {
        for (var x = 0; x <= 2; x++) {
            let at = clamp(vec2i(c0) + vec2i(x, y) - 1, vec2i(0), last);
            let c = squeeze(textureLoad(t_scene, at, 0).rgb);
            lo = min(lo, c);
            hi = max(hi, c);
            sum += c * (wx[x] * wy[y]);
            // The corners and the middle find the nearest surface well enough.
            if (((x + y) & 1) == 0) { near = max(near, textureLoad(t_depth, at, 0)); }
        }
    }
    let now = sum;
    let p = world_at(i.uv, max(near, 1e-7));
    let old = G.prev_view_proj * vec4f(p, 1.0);
    let ouv = old.xy / old.w * vec2f(0.5, -0.5) + 0.5;
    var a = 1.0;
    var past = now;
    if (G.jitter.z > 0.0 && all(ouv > vec2f(0.0)) && all(ouv < vec2f(1.0)) && old.w > 0.0) {
        past = unpack(textureSampleLevel(t_other, clampy, ouv, 0.0).rgb);
        let pad = (hi - lo) * 0.12;
        past = clamp(past, lo - pad, hi + pad);
        let moved = length((ouv - i.uv) * vec2f(textureDimensions(t_other)));
        // Trust a sample more when it falls close to this pixel.
        let d = pos - (c0 + 0.5);
        let hit = exp(-dot(d, d) * 3.0);
        a = mix(0.05, 0.14, hit) + clamp(moved * 0.004, 0.0, 0.1);
    }
    // Noise of one step keeps slow changes from sticking between two steps.
    let grain = (hash21(i.clip.xy + G.jitter.xy * 977.0) - 0.5) / 1023.0;
    return vec4f(sqrt(mix(past, now, a)) + grain, 1.0);
}
fn tone(x: vec3f) -> vec3f {
    // Filmic curve by Krzysztof Narkowicz.
    let c = x * 0.8;
    return clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), vec3f(0.0), vec3f(1.0));
}
@fragment fn fs_final(i: Full) -> @location(0) vec4f {
    let s = vec2f(textureDimensions(t_scene));
    let at = vec2i(clamp(i.uv * s, vec2f(0.0), s - 1.0));
    var c = unpack(textureLoad(t_scene, at, 0).rgb);
    // Gentle sharpening against the four neighbours.
    let m = vec2i(s) - 1;
    let n = unpack(textureLoad(t_scene, min(at + vec2i(1, 0), m), 0).rgb) + unpack(textureLoad(t_scene, max(at - vec2i(1, 0), vec2i(0)), 0).rgb)
          + unpack(textureLoad(t_scene, min(at + vec2i(0, 1), m), 0).rgb) + unpack(textureLoad(t_scene, max(at - vec2i(0, 1), vec2i(0)), 0).rgb);
    c = max(c * 1.6 - n * 0.15, vec3f(0.0));
    c = tone(spread(min(c, vec3f(0.995))));
    let g = dot(c, vec3f(0.3, 0.59, 0.11));
    c = mix(vec3f(g), c, 1.08);
    let v = i.uv - 0.5;
    c *= 1.0 - dot(v, v) * 0.18;
    let out = pow(max(c, vec3f(0.0)), vec3f(1.0 / 2.2));
    return vec4f(out + (hash21(i.clip.xy) - 0.5) / 255.0, 1.0);
}
@fragment fn fs_shade(i: Full) -> @location(0) vec4f {
    // Occlusion, blurred over 4 x 4 half-size texels, multiplies the scene.
    let s = vec2f(textureDimensions(t_other));
    var o = 0.0;
    for (var y = 0; y < 2; y++) {
        for (var x = 0; x < 2; x++) {
            o += textureSampleLevel(t_other, clampy, i.uv + (vec2f(f32(x), f32(y)) * 2.0 - 1.0) / s, 0.0).r;
        }
    }
    let d = depth_at(i.uv);
    let far = distance(world_at(i.uv, max(d, 1e-7)), G.cam.xyz);
    let k = mix(o * 0.25, 1.0, clamp(1.0 - exp(-far * G.horizon.w * 1.5), 0.0, 1.0));
    return vec4f(vec3f(k), 1.0);
}
