//! Road cross-sections as data (C11b).
use lwr_core::ClassMask;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
pub enum RoadClass {
    Path,
    Local,
    Rural,
    Collector,
    Ramp,
    Arterial,
    Ring,
    Motorway,
}
impl RoadClass {
    pub fn name(self) -> &'static str {
        ["Path", "Local", "Rural", "Collector", "Ramp", "Arterial", "Roundabout", "Motorway"][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum StripKind {
    Forward,
    Back,
    Pavement,
    Verge,
    Parking,
    Median,
    Shoulder,
}
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Strip {
    pub kind: StripKind,
    pub width: f32,
    pub mask: ClassMask,
}
impl Strip {
    pub fn is_lane(&self) -> bool {
        matches!(self.kind, StripKind::Forward | StripKind::Back)
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Surface {
    #[default]
    Asphalt,
    Paved,
    Dirt,
    Heavy,
}

/// A lane's place in the cross-section. `idx` 0 is the kerb (left) lane in its own direction.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct LaneSlot {
    pub forward: bool,
    pub idx: u8,
    /// Metres left of the centre line looking forward.
    pub offset: f32,
    pub width: f32,
    pub mask: ClassMask,
    /// A raised median lies between this lane and the next lane towards the centre.
    pub barrier_right: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct RoadType {
    pub id: String,
    pub name: String,
    pub class: RoadClass,
    /// km/h
    pub speed: f32,
    /// ZMW per metre
    pub cost: f32,
    pub strips: Vec<Strip>,
    pub surface: Surface,
    pub bus_bays: bool,
    pub raised_crossings: bool,
    pub custom: bool,
}

#[derive(Deserialize)]
struct RawRoad {
    id: String,
    name: String,
    class: RoadClass,
    speed: f32,
    cost: f32,
    strips: String,
    #[serde(default)]
    surface: Surface,
    #[serde(default)]
    bus_bays: bool,
    #[serde(default)]
    crossings: String,
}

/// Letter codes: F/B lanes (b bus and taxi, t lorry and slow), P pavement, V verge, K parking, M median, S shoulder.
pub fn parse_strips(s: &str) -> Result<Vec<Strip>, String> {
    s.split_whitespace()
        .map(|w| {
            let split = w.find(|c: char| c.is_ascii_digit()).ok_or(format!("strip '{w}' has no width"))?;
            let width: f32 = w[split..].parse().map_err(|_| format!("strip '{w}' has a bad width"))?;
            let (kind, mask) = match &w[..split] {
                "F" => (StripKind::Forward, ClassMask::ALL),
                "B" => (StripKind::Back, ClassMask::ALL),
                "Fb" => (StripKind::Forward, ClassMask::TRANSIT),
                "Bb" => (StripKind::Back, ClassMask::TRANSIT),
                "Ft" => (StripKind::Forward, ClassMask::ALL),
                "Bt" => (StripKind::Back, ClassMask::ALL),
                "P" => (StripKind::Pavement, ClassMask::NONE),
                "V" => (StripKind::Verge, ClassMask::NONE),
                "K" => (StripKind::Parking, ClassMask::NONE),
                "M" => (StripKind::Median, ClassMask::NONE),
                "S" => (StripKind::Shoulder, ClassMask::NONE),
                k => return Err(format!("unknown strip '{k}'")),
            };
            Ok(Strip { kind, width, mask })
        })
        .collect()
}

impl RoadType {
    pub fn width(&self) -> f32 {
        self.strips.iter().map(|s| s.width).sum()
    }
    pub fn half(&self) -> f32 {
        self.width() * 0.5
    }
    /// Distance from the centre line to the edge of the carriageway (kerb), left and right.
    pub fn carriageway(&self) -> (f32, f32) {
        let paved = |s: &Strip| !matches!(s.kind, StripKind::Pavement | StripKind::Verge);
        let l: f32 = self.strips.iter().take_while(|s| !paved(s)).map(|s| s.width).sum();
        let r: f32 = self.strips.iter().rev().take_while(|s| !paved(s)).map(|s| s.width).sum();
        (self.half() - l, self.half() - r)
    }
    /// (strip, offset of its centre, positive left).
    pub fn placed(&self) -> impl Iterator<Item = (Strip, f32)> + '_ {
        let mut x = self.half();
        self.strips.iter().map(move |s| {
            let c = x - s.width * 0.5;
            x -= s.width;
            (*s, c)
        })
    }
    /// Lanes ordered kerb to centre, forward direction first.
    pub fn lanes(&self) -> Vec<LaneSlot> {
        let strips: Vec<(Strip, f32)> = self.placed().collect();
        let mut out = Vec::new();
        for (dir, kind) in [(true, StripKind::Forward), (false, StripKind::Back)] {
            let mut order: Vec<usize> = (0..strips.len()).filter(|i| strips[*i].0.kind == kind).collect();
            if !dir {
                order.reverse();
            }
            for (idx, &i) in order.iter().enumerate() {
                let barrier = order.get(idx + 1).is_some_and(|&j| {
                    let (a, b) = (i.min(j), i.max(j));
                    strips[a + 1..b].iter().any(|(s, _)| s.kind == StripKind::Median)
                });
                out.push(LaneSlot { forward: dir, idx: idx as u8, offset: strips[i].1, width: strips[i].0.width, mask: strips[i].0.mask, barrier_right: barrier });
            }
        }
        out
    }
    pub fn count(&self, forward: bool) -> usize {
        let k = if forward { StripKind::Forward } else { StripKind::Back };
        self.strips.iter().filter(|s| s.kind == k).count()
    }
    pub fn one_way(&self) -> bool {
        self.count(false) == 0
    }
    pub fn has_median(&self) -> bool {
        self.strips.iter().any(|s| s.kind == StripKind::Median)
    }
    pub fn has_pavement(&self) -> bool {
        self.strips.iter().any(|s| s.kind == StripKind::Pavement)
    }
    pub fn parking_sides(&self) -> usize {
        self.strips.iter().filter(|s| s.kind == StripKind::Parking).count()
    }
    /// The same road with one more lane next to the centre in the forward direction: a turn pocket.
    pub fn with_pocket(&self) -> Self {
        let mut r = self.clone();
        let at = r.strips.iter().rposition(|s| s.kind == StripKind::Forward).map_or(0, |i| i + 1);
        // A wide median gives up space first.
        if let Some(m) = r.strips.get_mut(at).filter(|s| s.kind == StripKind::Median) {
            m.width = (m.width - 3.0).max(0.8);
        }
        r.strips.insert(at, Strip { kind: StripKind::Forward, width: 3.0, mask: ClassMask::ALL });
        r.id = format!("{}+pocket", self.id);
        r.name = format!("{} with turn lane", self.name);
        r.cost *= 1.25;
        r
    }
    /// Checks a player's own cross-section.
    pub fn validate(&self) -> Result<(), String> {
        let lanes = self.strips.iter().filter(|s| s.is_lane()).count();
        if lanes == 0 && self.class != RoadClass::Path {
            return Err("A road needs at least one lane.".into());
        }
        if lanes > 12 {
            return Err("A road can have at most 12 lanes.".into());
        }
        if self.width() > 60.0 {
            return Err("A road can be at most 60 m wide.".into());
        }
        if self.strips.iter().any(|s| s.is_lane() && !(2.5..=5.5).contains(&s.width)) {
            return Err("Lanes must be between 2.5 m and 5.5 m wide.".into());
        }
        let last_f = self.strips.iter().rposition(|s| s.kind == StripKind::Forward);
        let first_b = self.strips.iter().position(|s| s.kind == StripKind::Back);
        if let (Some(f), Some(b)) = (last_f, first_b)
            && f > b
        {
            return Err("Traffic drives on the left: forward lanes must be to the left of oncoming lanes.".into());
        }
        if last_f.is_none() && first_b.is_some() {
            return Err("A one-way road must use forward lanes.".into());
        }
        Ok(())
    }
}

pub type RoadIx = u16;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RoadLib {
    pub types: Vec<RoadType>,
}
impl Default for RoadLib {
    fn default() -> Self {
        let raw: Vec<RawRoad> = serde_json::from_str(include_str!("../data/roads.json")).expect("roads.json");
        Self {
            types: raw
                .into_iter()
                .map(|r| RoadType { strips: parse_strips(&r.strips).expect("strips"), id: r.id, name: r.name, class: r.class, speed: r.speed, cost: r.cost, surface: r.surface, bus_bays: r.bus_bays, raised_crossings: r.crossings == "raised", custom: false })
                .collect(),
        }
    }
}
impl RoadLib {
    pub fn find(&self, id: &str) -> Option<RoadIx> {
        self.types.iter().position(|t| t.id == id).map(|i| i as RoadIx)
    }
    pub fn ix(&self, id: &str) -> RoadIx {
        self.find(id).unwrap_or_else(|| panic!("unknown road type {id}"))
    }
    pub fn get(&self, i: RoadIx) -> &RoadType {
        &self.types[i as usize]
    }
    /// Adds a type, or returns the existing one with the same id.
    pub fn add(&mut self, t: RoadType) -> RoadIx {
        self.find(&t.id).unwrap_or_else(|| {
            self.types.push(t);
            self.types.len() as RoadIx - 1
        })
    }
    pub fn pocket(&mut self, i: RoadIx) -> RoadIx {
        let t = self.get(i).with_pocket();
        self.add(t)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn library_is_valid() {
        let l = RoadLib::default();
        assert!(l.types.len() >= 30);
        for t in &l.types {
            t.validate().unwrap_or_else(|e| panic!("{}: {e}", t.id));
            let lanes = t.lanes();
            for w in lanes.windows(2).filter(|w| w[0].forward == w[1].forward) {
                assert!((w[0].offset > w[1].offset) == w[0].forward, "{}: lanes run kerb to centre", t.id);
            }
            assert!(lanes.iter().filter(|x| x.forward).all(|x| t.one_way() || x.offset > 0.0 || t.id == "art_2_climb" || t.id == "rural_pass" || t.id == "mway_4_climb"), "{}", t.id);
        }
    }
    #[test]
    fn pockets_add_a_centre_lane() {
        let mut l = RoadLib::default();
        let a = l.ix("art_4");
        let p = l.pocket(a);
        assert_eq!(l.get(p).count(true), 3);
        assert_eq!(l.get(p).count(false), 2);
        assert_eq!(l.pocket(a), p, "made once");
        l.get(p).validate().unwrap();
    }
    #[test]
    fn wrong_side_is_refused() {
        let mut t = RoadLib::default().types[1].clone();
        t.strips.reverse();
        assert!(t.validate().is_err());
    }
}
