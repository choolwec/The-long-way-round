//! Draws every junction template as an SVG contact sheet: `cargo run -p lwr-world --example sheet > sheet.html`.
use lwr_core::*;
use lwr_world::*;
fn main() {
    println!("<body style='margin:0;background:#dfe8d8;font:12px sans-serif'><div style='display:grid;grid-template-columns:repeat(8,240px)'>");
    for t in template::library() {
        let mut net = Network::default();
        let ground = Terrain::flat();
        let p = template::Params { scale: 1.0, arms: t.arms.map_or(4, |a| a[0]), ..Default::default() };
        let placed = template::place(&mut net, &ground, &Tuning::default(), t, &p, vec2(0.0, 0.0), None).unwrap();
        let g = LaneGraph::build(&net, &ground, &Tuning::default());
        let r = placed.ports.iter().map(|n| net.node(*n).pos.abs().max_element()).fold(60.0, f32::max) * if t.family == template::Family::Interchange { 0.8 } else { 1.0 };
        println!("<div>{} ({:.0} m)<svg width=238 height=238 viewBox='{} {} {} {}'>", t.name, r * 2.0, -r, -r, 2.0 * r, 2.0 * r);
        let line = |pts: &[Vec3], c: &str, w: f32| {
            let s: Vec<String> = pts.iter().map(|p| format!("{:.1},{:.1}", p.x, -p.y)).collect();
            println!("<polyline points='{}' fill=none stroke='{c}' stroke-width={w} />", s.join(" "));
        };
        let mut order: Vec<_> = net.segs().keys().collect();
        let z = |s: SegId| g.seg(s).unwrap().centre.at(20.0).z;
        order.sort_by(|a, b| z(*a).total_cmp(&z(*b)));
        for s in order {
            line(g.seg(s).unwrap().centre.points(), if net.seg(s).structure == Structure::Bridge { "#667" } else { "#444" }, net.road(s).width());
            for l in g.lanes.iter().filter(|l| l.seg == s) {
                line(l.path.points(), "#ddd", r / 220.0);
            }
        }
        for c in &g.conns {
            line(c.path.points(), if c.rank < 4 { "#4c4" } else { "#e93" }, r / 180.0);
        }
        println!("</svg></div>");
    }
}
