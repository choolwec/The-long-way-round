//! How long the game thinks about work that is only being planned, as the pointer moves: `planning [save]`.
use glam::{Vec2, vec2};
use lwr_city::*;
use lwr_world::{edit::*, shape, template};

fn main() {
    let f = std::env::args().nth(1).unwrap_or("docs/testing/saves/twenty-years-busy.lwr".into());
    let mut g = Game::load(&std::fs::read(f).unwrap()).unwrap();
    let tuning = g.tuning.clone();
    let road = g.world.net.lib.find("art_4").unwrap();
    for what in ["road", "r_2", "i_diamond", "i_clover"] {
        let mut ms: Vec<f32> = vec![];
        let mut fine = 0;
        let mut no: std::collections::BTreeMap<String, u32> = Default::default();
        for i in 0..60 {
            let at = Vec2::from_angle(i as f32 * 2.4) * (i as f32 * 32.0);
            let t = std::time::Instant::now();
            let r = g.trial(
                |net, land| match template::find(what) {
                    Some(t) => shape::place_joined(net, land, &tuning, t, &Default::default(), at, None),
                    None => {
                        let (a, b) = (Anchor::Free(at), Anchor::Free(at + vec2(260.0, 90.0)));
                        build_road(net, land, &RoadPlan { a, b, bend: None, road, elev: (0.0, 0.0), structure: None })
                    }
                },
                |_, _, _| (),
            );
            match r {
                Ok(_) => fine += 1,
                Err(e) => *no.entry(e).or_default() += 1,
            }
            ms.push(t.elapsed().as_secs_f32() * 1000.0);
        }
        ms.sort_by(f32::total_cmp);
        println!("{what:14} median {:5.1} ms, slowest tenth from {:5.1} ms, {fine} of 60 could be built", ms[30], ms[54]);
        no.iter().for_each(|(e, n)| println!("    {n} times: {e}"));
    }
}
