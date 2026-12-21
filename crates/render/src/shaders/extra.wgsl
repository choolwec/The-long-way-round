// Sky, water, pools of light, overlays and drawn lines.
struct SkyOut { @builtin(position) clip: vec4f, @location(0) ndc: vec2f };
@vertex fn vs_sky(@builtin(vertex_index) k: u32) -> SkyOut {
    var o: SkyOut;
    let p = vec2f(f32((k << 1u) & 2u), f32(k & 2u)) * 2.0 - 1.0;
    o.clip = vec4f(p, 0.0, 1.0);
    o.ndc = p;
    return o;
}
@fragment fn fs_sky(i: SkyOut) -> @location(0) vec4f {
    let a = G.inv_view_proj * vec4f(i.ndc, 0.5, 1.0);
    let d = normalize(a.xyz / a.w - G.cam.xyz);
    var c = sky(d);
    let night = G.sun_col.w;
    let disc = smoothstep(0.99985, 0.99993, dot(d, G.sun.xyz));
    c += mix(vec3f(30.0, 26.0, 20.0), vec3f(1.6, 1.7, 1.9), night) * disc * (1.0 - G.zenith.w * 0.8);
    if (d.z > 0.0) {
        // Two sheets of cloud.
        let q = d.xy / (d.z + 0.12);
        let t = G.cam.w * 0.0016;
        let n = textureSampleLevel(noise_tex, wrap, q * 0.09 + t, 1.0).r * 0.6 + textureSampleLevel(noise_tex, wrap, q * 0.31 - t * 0.6, 1.0).g * 0.4;
        let k = smoothstep(0.62 - G.zenith.w * 0.4, 0.86 - G.zenith.w * 0.28, n) * smoothstep(0.02, 0.2, d.z);
        let lit = mix(G.horizon.rgb * 1.05, G.sun_col.rgb * 0.5 + G.zenith.rgb * 0.7, 0.5 - G.zenith.w * 0.25);
        c = mix(c, lit, k * 0.8);
        let star = step(0.9975, hash21(floor(d.xy / (d.z + 0.4) * 260.0)));
        c += vec3f(0.5) * star * night * night * (1.0 - k);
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
@fragment fn fs_water(i: WaterOut) -> @location(0) vec4f {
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
struct GlowOut { @builtin(position) clip: vec4f, @location(0) q: vec2f, @location(1) col: vec4f, @location(2) p: vec3f };
@vertex fn vs_glow(@builtin(vertex_index) k: u32, @location(0) pos: vec3f, @location(1) dir: vec2f, @location(2) size: vec2f, @location(3) col: vec4f) -> GlowOut {
    var c = array<vec2f, 6>(vec2f(-1.0, -1.0), vec2f(1.0, -1.0), vec2f(1.0, 1.0), vec2f(-1.0, -1.0), vec2f(1.0, 1.0), vec2f(-1.0, 1.0));
    var o: GlowOut;
    o.q = c[k];
    let l = o.q * size;
    var p = pos + vec3f(l.x * dir.x - l.y * dir.y, l.x * dir.y + l.y * dir.x, 0.0);
    p += (G.cam.xyz - p) * 0.004;
    o.p = p;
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
