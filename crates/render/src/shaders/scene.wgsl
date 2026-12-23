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
    let a = nz(i.p.xy, 9.0);
    let b = nz(i.p.xy, 97.0);
    let fine = nz(i.p.xy, 1.7).r;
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
    if (G.misc.x > 0.0 && i.mat != 9u) {
        // Overlays read best on a paler, greyer city.
        let g = dot(s.albedo, vec3f(0.3, 0.55, 0.15));
        s.albedo = mix(s.albedo, vec3f(g * 0.6 + 0.06), G.misc.x * 0.7);
    }
    return vec4f(light(i.p, s), 1.0);
}
