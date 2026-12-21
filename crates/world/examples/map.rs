//! Draws the start map as an SVG: `cargo run -p lwr-world --example map > map.html`.
use lwr_core::*;
use lwr_world::area::*;
use lwr_world::*;
fn main() {
    let w = World::generate(1);
    println!("<body style='margin:0'><svg width=1560 height=1560 viewBox='-3000 -3000 6000 6000'>");
    for (i, c) in w.areas.cells.iter().enumerate() {
        let p = AreaMap::centre(i);
        let col = match (c.kind, c.level) {
            (AreaType::Water, _) => "#9cc7e8",
            (AreaType::Countryside, _) => "#dfe9c8",
            (AreaType::Escarpment, 1) => "#c9bf9f",
            (AreaType::Escarpment, _) => "#d8c7e8",
            (AreaType::Residential, 1) => "#f3e3b8",
            (AreaType::Residential, _) => "#f0d59a",
            (AreaType::Commercial, _) => "#b9c9ee",
            (AreaType::Industry, _) => "#d4b9b0",
        };
        println!("<rect x={} y={} width=101 height=101 fill='{col}'/>", p.x - 50.0, -p.y - 50.0);
    }
    for b in w.buildings.values() {
        let s: Vec<String> = b.obb.corners().iter().map(|p| format!("{:.0},{:.0}", p.x, -p.y)).collect();
        println!("<polygon points='{}' fill='{}'/>", s.join(" "), if b.site.is_some() { "#d33" } else { "#776" });
    }
    let mut v: Vec<_> = w.net.segs().iter().collect();
    v.sort_by_key(|(s, _)| w.net.road(*s).class);
    for (id, s) in v {
        let pts: Vec<String> = s.curve.flatten(8.0).iter().map(|p| format!("{:.0},{:.0}", p.x, -p.y)).collect();
        println!("<polyline points='{}' fill=none stroke='{}' stroke-width={} />", pts.join(" "), if s.structure == Structure::Bridge { "#a33" } else if s.owner == Owner::Authority { "#555" } else { "#111" }, w.net.road(id).width());
    }
    println!("</svg>");
}
