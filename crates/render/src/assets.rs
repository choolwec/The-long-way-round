//! Detailed models read from `assets/models`. The rules for the files are in docs/models/STANDARD.md.
//! A file named after a `Model` replaces the one built in code; any other file is a prop, placed by name.
//! With detailed models off, or a file missing, the game draws what it always drew.
use crate::mesh::*;
use crate::models::{Inst, Model};
use lwr_core::*;
use rayon::prelude::*;
use serde_json::Value;
use std::collections::HashMap;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, Ordering};

include!(concat!(env!("OUT_DIR"), "/model_files.rs"));

/// Places in a set of levels. `CLOSE` may be empty, and then `NEAR` is drawn.
pub const NEAR: usize = 0;
pub const FAR: usize = 1;
pub const CLOSE: usize = 2;
/// Trees over a kilometre away. Made from `FAR` at the start; other models have none, and then `FAR` is drawn.
pub const SPECK: usize = 3;
pub type Levels = [Mesh; 3];

/// Most triangles for close, near and far, by folder. Checked by a test.
pub const LIMITS: [(&str, [usize; 3]); 6] = [
    ("vehicles", [14_000, 2_500, 300]),
    ("trees", [9_000, 1_500, 160]),
    ("life", [5_000, 900, 120]),
    ("street", [5_000, 900, 120]),
    ("buildings", [5_000, 1_000, 120]),
    ("landmarks", [90_000, 25_000, 3_000]),
];
/// Largest file, in bytes, and largest folder.
pub const FILE_LIMIT: usize = 8 << 20;
pub const GROUP_LIMIT: usize = 40 << 20;

static ON: AtomicBool = AtomicBool::new(true);
static KIT: OnceLock<Kit> = OnceLock::new();

/// Turns detailed models on or off. Counts only before the first picture is drawn.
pub fn use_detail(on: bool) {
    ON.store(on, Ordering::Relaxed);
}

#[derive(Default)]
pub struct Kit {
    /// By `Model`, then variant. Empty where the model built in code is used.
    pub models: Vec<Vec<Levels>>,
    pub props: Vec<(String, Levels)>,
    /// Half the size of each prop, and whether it lies flat and throws no shadow.
    pub sizes: Vec<(Vec3, bool)>,
    names: HashMap<String, u16>,
}

/// A prop placed in the standing city.
#[derive(Clone, Copy, Debug)]
pub struct Placed {
    pub prop: u16,
    /// Drawn from any distance, and not only near the camera.
    pub always: bool,
    pub inst: Inst,
}

pub fn kit() -> &'static Kit {
    KIT.get_or_init(|| {
        if ON.load(Ordering::Relaxed) && std::env::var("LWR_DETAIL").map_or(true, |v| v != "0") { Kit::read(FILES) } else { Kit { models: vec![vec![]; Model::COUNT], ..Default::default() } }
    })
}
/// The prop with this file name, if there is one.
pub fn prop(name: &str) -> Option<u16> {
    kit().names.get(name).copied()
}

impl Kit {
    fn read(files: &[(&str, &str, &[u8])]) -> Self {
        let mut k = Self { models: vec![vec![]; Model::COUNT], ..Default::default() };
        let made: Vec<_> = files.par_iter().map(|(_, name, bytes)| (*name, read(bytes))).collect();
        for (name, levels) in made {
            // A broken file must not stop the game.
            let levels = match levels {
                Ok(l) => l,
                Err(e) => {
                    eprintln!("model {name}: {e}");
                    continue;
                }
            };
            match model_of(name) {
                Some(m) => k.models[m as usize].push(levels),
                None => {
                    k.names.insert(name.into(), k.props.len() as u16);
                    k.sizes.push(size(name, &levels[NEAR]));
                    k.props.push((name.into(), levels));
                }
            }
        }
        k
    }
}
/// Half the size of a prop, and whether it lies flat and throws no shadow.
fn size(name: &str, m: &Mesh) -> (Vec3, bool) {
    let (lo, hi) = bounds(m);
    ((hi - lo) * 0.5, matches!(name, "yard_bed" | "yard_rim" | "yard_rim_worn"))
}
/// `saloon` and `saloon_2` are both the saloon.
pub fn model_of(file: &str) -> Option<Model> {
    let base = file.rsplit_once('_').filter(|x| x.1.parse::<u8>().is_ok()).map_or(file, |x| x.0);
    Model::ALL.into_iter().find(|m| format!("{m:?}").to_lowercase() == base)
}

const MATS: [(&str, Mat); 20] = [("asphalt", Mat::Asphalt), ("paving", Mat::Paving), ("paint", Mat::Paint), ("grass", Mat::Grass), ("concrete", Mat::Concrete), ("dirt", Mat::Dirt), ("metal", Mat::Metal), ("glass", Mat::Glass), ("lamp", Mat::Lamp), ("leaf", Mat::Leaf), ("body", Mat::Body), ("matte", Mat::Matte), ("headlamp", Mat::HeadLamp), ("taillamp", Mat::TailLamp), ("indicatorleft", Mat::IndicatorLeft), ("indicatorright", Mat::IndicatorRight), ("bark", Mat::Bark), ("signal", Mat::Signal), ("roof", Mat::Roof), ("siren", Mat::Siren)];

/// Reads a binary glTF file with nodes named `close`, `near` and `far`.
pub fn read(b: &[u8]) -> Result<Levels, String> {
    let word = |at: usize| b.get(at..at + 4).map(|x| u32::from_le_bytes(x.try_into().unwrap()) as usize).ok_or("cut short");
    if b.get(..4) != Some(b"glTF") {
        return Err("not a glb file".into());
    }
    let n = word(12)?;
    let json: Value = serde_json::from_slice(b.get(20..20 + n).ok_or("cut short")?).map_err(|e| e.to_string())?;
    let bin = b.get(28 + n..).ok_or("no data")?;
    let num = |v: &Value, k: &str| v[k].as_u64().unwrap_or(0) as usize;
    // Numbers of one accessor, `per` to a row.
    let values = |ix: &Value| -> Result<(Vec<f32>, usize), String> {
        let a = &json["accessors"][ix.as_u64().ok_or("missing accessor")? as usize];
        let v = &json["bufferViews"][num(a, "bufferView")];
        let per = match a["type"].as_str() {
            Some("SCALAR") => 1,
            Some("VEC2") => 2,
            Some("VEC3") => 3,
            Some("VEC4") => 4,
            _ => return Err("unknown accessor type".into()),
        };
        let kind = num(a, "componentType");
        let size = match kind {
            5121 => 1,
            5123 => 2,
            5125 | 5126 => 4,
            _ => return Err("unknown number type".into()),
        };
        let whole = a["normalized"].as_bool().unwrap_or(false);
        let stride = num(v, "byteStride").max(per * size);
        let start = num(v, "byteOffset") + num(a, "byteOffset");
        let count = num(a, "count");
        let mut out = Vec::with_capacity(count * per);
        for i in 0..count {
            for c in 0..per {
                let at = start + i * stride + c * size;
                let x = bin.get(at..at + size).ok_or("data cut short")?;
                out.push(match kind {
                    5121 => x[0] as f32 / if whole { 255.0 } else { 1.0 },
                    5123 => u16::from_le_bytes([x[0], x[1]]) as f32 / if whole { 65535.0 } else { 1.0 },
                    5125 => u32::from_le_bytes([x[0], x[1], x[2], x[3]]) as f32,
                    _ => f32::from_le_bytes([x[0], x[1], x[2], x[3]]),
                });
            }
        }
        Ok((out, per))
    };
    // glTF colours are linear; the game keeps them as seen on a screen.
    let seen = |x: f32| ((if x <= 0.003_130_8 { x * 12.92 } else { 1.055 * x.powf(1.0 / 2.4) - 0.055 }) * 255.0).round().clamp(0.0, 255.0) as u8;
    let mut out: Levels = Default::default();
    for node in json["nodes"].as_array().into_iter().flatten().filter(|n| n["mesh"].is_u64()) {
        let name = node["name"].as_str().unwrap_or("");
        let level = match name {
            "near" => NEAR,
            "far" => FAR,
            "close" => CLOSE,
            _ => return Err(format!("a part is named {name:?}, not close, near or far")),
        };
        if ["translation", "rotation", "scale", "matrix"].iter().any(|k| !node[*k].is_null()) {
            return Err(format!("{name} is moved, turned or scaled: apply it to the mesh first"));
        }
        let m = &mut out[level];
        for p in json["meshes"][num(node, "mesh")]["primitives"].as_array().into_iter().flatten() {
            let mat = &json["materials"][p["material"].as_u64().ok_or("a face has no material")? as usize];
            let full = mat["name"].as_str().unwrap_or("");
            let word = full.split('.').next().unwrap_or("").to_lowercase();
            let kind = MATS.iter().find(|x| x.0 == word).ok_or(format!("unknown material {full:?}"))?.1;
            let at = &p["attributes"];
            let (pos, _) = values(&at["POSITION"])?;
            let (nrm, _) = values(&at["NORMAL"])?;
            let col = at["COLOR_0"].is_u64().then(|| values(&at["COLOR_0"])).transpose()?;
            let uv = at["TEXCOORD_0"].is_u64().then(|| values(&at["TEXCOORD_0"])).transpose()?;
            let base = m.v.len() as u32;
            for i in 0..pos.len() / 3 {
                let c = col.as_ref().map_or([255; 4], |(c, per)| [seen(c[i * per]), seen(c[i * per + 1]), seen(c[i * per + 2]), 255]);
                // Signal lamps say which light they are in red: 1, 2 or 3.
                let c = if kind == Mat::Signal { [if c[0] > 200 && c[1] < 100 { 1 } else if c[0] > 200 { 2 } else { 3 }, 0, 0, 255] } else { c };
                let t = uv.as_ref().map_or(Vec2::ZERO, |(t, _)| vec2(t[i * 2], t[i * 2 + 1]));
                m.vert(Vec3::from_slice(&pos[i * 3..]), Vec3::from_slice(&nrm[i * 3..]), kind, c, t);
            }
            let (ix, _) = values(&p["indices"])?;
            if ix.iter().any(|i| *i as usize >= pos.len() / 3) {
                return Err("an index points past the end".into());
            }
            m.i.extend(ix.iter().map(|i| *i as u32 + base));
        }
    }
    if out[NEAR].i.is_empty() || out[FAR].i.is_empty() {
        return Err("near and far are both needed".into());
    }
    Ok(out)
}

/// What is wrong with one file, if anything.
pub fn faults(group: &str, name: &str, bytes: &[u8]) -> Vec<String> {
    let mut out = vec![];
    let Some((_, max)) = LIMITS.iter().find(|l| l.0 == group) else { return vec![format!("{group} is not one of the folders")] };
    if bytes.len() > FILE_LIMIT {
        out.push(format!("{} bytes, over {FILE_LIMIT}", bytes.len()));
    }
    let l = match read(bytes) {
        Ok(l) => l,
        Err(e) => return vec![e],
    };
    for (k, level, max) in [(CLOSE, "close", max[0]), (NEAR, "near", max[1]), (FAR, "far", max[2])] {
        let n = l[k].i.len() / 3;
        if n > max {
            out.push(format!("{level} has {n} triangles, over {max}"));
        }
    }
    let (lo, hi) = bounds(&l[NEAR]);
    if lo.z < -3.0 || lo.z > 0.6 && model_of(name).is_none() && group != "buildings" {
        out.push(format!("stands at {:.2} m, not on the ground", lo.z));
    }
    if let Some(m) = model_of(name).filter(|_| group == "vehicles") {
        let long = hi.x - lo.x;
        if (long / m.length() - 1.0).abs() > 0.06 {
            out.push(format!("is {long:.2} m long, not {:.2}", m.length()));
        }
        if (hi.x + lo.x).abs() > 0.25 || (hi.y + lo.y).abs() > 0.25 {
            out.push("is not centred".into());
        }
    }
    for k in [FAR, CLOSE].into_iter().filter(|k| !l[*k].i.is_empty()) {
        let (a, b) = bounds(&l[k]);
        if (a - lo).abs().max((b - hi).abs()).max_element() > 0.25 + (hi - lo).max_element() * 0.08 {
            out.push(format!("{} has another size than near", if k == FAR { "far" } else { "close" }));
        }
    }
    out
}
/// A mesh for when it is a few points high: corners in the same box of a grid become one, and faces that fold up go.
pub fn speck(m: &Mesh, grid: Vec3) -> Mesh {
    let (lo, hi) = bounds(m);
    let cell = (hi - lo) / grid + 1e-4;
    let mut boxes: std::collections::BTreeMap<([i32; 3], i8), (Vec<Vert>, u32)> = Default::default();
    let key = |v: &Vert| (((Vec3::from(v.pos) - lo) / cell).floor().as_ivec3().to_array(), v.nrm[3]);
    m.v.iter().for_each(|v| boxes.entry(key(v)).or_default().0.push(*v));
    let mut out = Mesh::default();
    let middle = (lo + hi) * 0.5;
    for (vs, at) in boxes.values_mut() {
        *at = out.v.len() as u32;
        let n = vs.len() as f32;
        // The corner farthest out keeps the outline as wide as it was.
        let far = vs.iter().max_by(|a, b| Vec3::from(a.pos).distance(middle).total_cmp(&Vec3::from(b.pos).distance(middle))).unwrap();
        let mean = |f: fn(&Vert, usize) -> f32, k: usize| vs.iter().map(|v| f(v, k)).sum::<f32>() / n;
        let nrm = Vec3::from_array([0, 1, 2].map(|k| mean(|v, k| v.nrm[k] as f32, k))).normalize_or(Vec3::Z) * 127.0;
        out.v.push(Vert { pos: far.pos, nrm: [nrm.x as i8, nrm.y as i8, nrm.z as i8, far.nrm[3]], col: [0, 1, 2, 3].map(|k| mean(|v, k| v.col[k] as f32, k) as u8), uv: far.uv });
    }
    let mut had = std::collections::BTreeSet::new();
    for t in m.i.chunks(3) {
        let [a, b, c] = [0, 1, 2].map(|k| boxes[&key(&m.v[t[k] as usize])].1);
        // Turned so that the lowest number leads, to find a face that is there twice.
        let t = if a < b && a < c { [a, b, c] } else if b < c { [b, c, a] } else { [c, a, b] };
        if a != b && b != c && c != a && had.insert(t) {
            out.i.extend(t);
        }
    }
    out
}
pub fn bounds(m: &Mesh) -> (Vec3, Vec3) {
    m.v.iter().fold((Vec3::splat(f32::MAX), Vec3::splat(f32::MIN)), |(a, b), v| (a.min(v.pos.into()), b.max(v.pos.into())))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn every_model_file_keeps_the_standard() {
        let bad: Vec<String> = FILES.par_iter().flat_map(|(g, n, b)| faults(g, n, b).into_iter().map(|f| format!("{g}/{n}: {f}")).collect::<Vec<_>>()).collect();
        assert!(bad.is_empty(), "\n{}", bad.join("\n"));
        for (g, _) in LIMITS {
            let size: usize = FILES.iter().filter(|f| f.0 == g).map(|f| f.2.len()).sum();
            assert!(size <= GROUP_LIMIT, "{g} holds {size} bytes, over {GROUP_LIMIT}");
        }
        let mut names: Vec<_> = FILES.iter().map(|f| f.1).collect();
        names.sort();
        assert!(names.windows(2).all(|w| w[0] != w[1]), "two files share a name");
    }
    #[test]
    fn names_find_models() {
        assert_eq!(model_of("saloon"), Some(Model::Saloon));
        assert_eq!(model_of("saloon_2"), Some(Model::Saloon));
        assert_eq!(model_of("signalhead"), Some(Model::SignalHead));
        assert_eq!(model_of("litter_bin"), None);
    }
    #[test]
    fn broken_files_are_refused_and_skipped() {
        assert!(read(b"").is_err());
        assert!(read(b"glTF\x02\0\0\0\xff\0\0\0\xff\xff\0\0JSON").is_err());
        let k = Kit::read(&[("street", "litter_bin", b"glTF")]);
        assert!(k.props.is_empty() && k.models.len() == Model::COUNT);
    }
}
