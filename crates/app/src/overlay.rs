//! Colours laid over the roads and the land.
use crate::settings::Palette;
use lwr_city::Game;
use lwr_core::*;
use lwr_world::AreaMap;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Overlay {
    #[default]
    Off,
    Flow,
    Speed,
    Delay,
    Lanes,
    Freight,
    Buses,
    Areas,
    Happy,
    Access,
    Parking,
    Noise,
    Crashes,
}
impl Overlay {
    pub const ALL: [Self; 13] = [Self::Off, Self::Flow, Self::Speed, Self::Delay, Self::Lanes, Self::Freight, Self::Buses, Self::Areas, Self::Happy, Self::Access, Self::Parking, Self::Noise, Self::Crashes];
    pub fn name(self) -> &'static str {
        ["No overlay", "Traffic", "Speed", "Time lost", "Lane use", "Lorries", "Buses", "Areas", "Satisfaction", "Journey quality", "Parking", "Noise and severance", "Crashes"][self as usize]
    }
    /// What the two ends of the scale mean.
    pub fn ends(self) -> Option<(&'static str, &'static str)> {
        Some(match self {
            Self::Flow => ("Quiet", "Full"),
            Self::Speed => ("Free-flowing", "Standing"),
            Self::Delay => ("No time lost", "Worst"),
            Self::Freight => ("Few lorries", "Many"),
            Self::Happy => ("Content", "Unhappy"),
            Self::Access => ("Quick journeys", "Slow"),
            Self::Parking => ("Spaces free", "Full"),
            Self::Noise => ("Quiet", "Loud and cut off"),
            _ => return None,
        })
    }
    pub fn text(self) -> &'static str {
        match self {
            Self::Off => "",
            Self::Flow => "Vehicles an hour in each lane, against what a lane can carry.",
            Self::Speed => "How fast traffic moves compared with the limit.",
            Self::Delay => "Seconds lost on each stretch in the last few minutes.",
            Self::Lanes => "Where each lane leads, and lanes kept for some vehicles.",
            Self::Freight => "Roads lorries use now, and roads closed to them (dark).",
            Self::Buses => "Bus lines and stops.",
            Self::Areas => "What the land is used for. Darker means denser.",
            Self::Happy => "How satisfied homes are with noise, upheaval and journeys.",
            Self::Access => "Journey times to and from each area against empty roads.",
            Self::Parking => "Share of parking spaces taken.",
            Self::Noise => "Noise and streets that are hard to cross.",
            Self::Crashes => "Crashes in the last three years.",
        }
    }
    pub fn on_ground(self) -> bool {
        matches!(self, Self::Areas | Self::Happy | Self::Access | Self::Parking | Self::Noise)
    }
}
pub const AREA_COLOURS: [(AreaType, [u8; 3]); 5] = [(AreaType::Residential, [104, 170, 98]), (AreaType::Commercial, [82, 130, 200]), (AreaType::Industry, [205, 160, 60]), (AreaType::Escarpment, [160, 110, 180]), (AreaType::Countryside, [190, 190, 160])];
/// Left, ahead, right, and more than one of them.
pub const TURN_COLOURS: [([u8; 3], &str); 6] = [([70, 150, 230], "Left"), ([150, 160, 170], "Straight on"), ([240, 150, 50], "Right"), ([60, 185, 170], "Left and straight on"), ([225, 200, 80], "Right and straight on"), ([190, 90, 200], "Buses, minibuses and taxis")];

fn pack(c: [u8; 3], a: u8) -> u32 {
    u32::from_le_bytes([c[0], c[1], c[2], a])
}

/// Colour for every lane and then every connector.
pub fn lanes(g: &Game, o: Overlay, p: Palette) -> Vec<u32> {
    let gr = &g.graph;
    let f = &g.traffic.flow;
    let n = gr.lanes.len() + gr.conns.len();
    let mut v = vec![0u32; n.max(1)];
    let mut by_link: Vec<u32> = vec![0; gr.links.len()];
    match o {
        Overlay::Flow | Overlay::Speed | Overlay::Delay => {
            for (i, l) in gr.links.iter().enumerate() {
                let bad = match o {
                    Overlay::Flow => f.hourly(f.stats.link_flow[i]) / (l.lanes.len() as f32 * 1100.0),
                    Overlay::Speed => 1.0 - (f.stats.link_speed[i] / l.speed.max(1.0)).min(1.0),
                    _ => (f.stats.delay[i].iter().sum::<f32>() / 900.0).sqrt(),
                };
                by_link[i] = pack(p.at(bad), 225);
            }
        }
        Overlay::Freight => {
            let mut count = vec![0u16; gr.links.len()];
            for x in f.veh.values().filter(|x| x.class == VehClass::Lorry && x.track != lwr_traffic::TRACK_NONE) {
                count[x.link() as usize] += 1;
            }
            for (i, l) in gr.links.iter().enumerate() {
                let shut = l.lanes.clone().all(|x| !gr.open.get(x as usize).copied().unwrap_or_default().has(VehClass::Lorry));
                by_link[i] = if shut { pack([45, 45, 60], 230) } else { pack(p.at(count[i] as f32 / (1.0 + l.len / 45.0)), 215) };
            }
        }
        Overlay::Lanes => {
            for (i, l) in gr.lanes.iter().enumerate() {
                let open = gr.open.get(i).copied().unwrap_or_default();
                let a = l.arrows & 0b111;
                let k = if !open.has(VehClass::Car) {
                    5
                } else if a == Turn::Left.bit() {
                    0
                } else if a == Turn::Right.bit() {
                    2
                } else if a == Turn::Left.bit() | Turn::Ahead.bit() {
                    3
                } else if a == Turn::Right.bit() | Turn::Ahead.bit() {
                    4
                } else {
                    1
                };
                v[i] = pack(TURN_COLOURS[k].0, 220);
            }
            for (i, c) in gr.conns.iter().enumerate() {
                let k = [0, 1, 2, 2][c.turn as usize];
                v[gr.lanes.len() + i] = pack(TURN_COLOURS[k].0, 130);
            }
            return v;
        }
        _ => return v,
    }
    for (i, l) in gr.links.iter().enumerate() {
        for x in l.lanes.clone() {
            v[x as usize] = by_link[i];
        }
    }
    for (i, c) in gr.conns.iter().enumerate() {
        v[gr.lanes.len() + i] = v[c.from as usize];
    }
    v
}

/// Colour for every square of land.
pub fn zones(g: &Game, o: Overlay, p: Palette) -> Vec<[u8; 4]> {
    let a = &g.world.areas.cells;
    a.iter()
        .enumerate()
        .map(|(i, c)| {
            let shade = |x: f32| {
                let k = p.at(x);
                [k[0], k[1], k[2], 215]
            };
            match o {
                Overlay::Areas => AREA_COLOURS.iter().find(|x| x.0 == c.kind).map_or([0; 4], |x| {
                    let k = 1.12 - 0.17 * c.level as f32;
                    [(x.1[0] as f32 * k).min(255.0) as u8, (x.1[1] as f32 * k).min(255.0) as u8, (x.1[2] as f32 * k).min(255.0) as u8, if c.kind == AreaType::Countryside { 60 } else { 225 }]
                }),
                Overlay::Happy if g.growth.content[i] > 0.0 => shade(1.15 - g.growth.content[i]),
                Overlay::Noise if g.growth.content[i] > 0.0 => shade(g.growth.noise[i] * 1.3),
                Overlay::Access if c.urban() => {
                    let z = &g.traffic.access[lwr_traffic::zone_of(AreaMap::centre(i))];
                    if z.trips > 2.0 { shade((z.ratio - 1.0) / 2.0) } else { [0; 4] }
                }
                Overlay::Parking if g.traffic.spaces[i] > 0 => shade(g.traffic.parked[i] as f32 / g.traffic.spaces[i] as f32),
                _ => [0; 4],
            }
        })
        .collect()
}
