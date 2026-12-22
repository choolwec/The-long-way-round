//! What the player has done across all cities: medals, best results of the short games, time played.
use lwr_city::Game;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::path::Path;

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Profile {
    pub medals: Vec<String>,
    /// Best score and medal of each short game.
    pub best: BTreeMap<String, (f32, u8)>,
    pub cities: u32,
    pub seconds: f64,
    pub works: u32,
    pub letters: u32,
}
impl Profile {
    pub fn load(dir: &Path) -> Self {
        std::fs::read_to_string(dir.join("profile.json")).ok().and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_default()
    }
    pub fn save(&self, dir: &Path) {
        if let Ok(t) = serde_json::to_string_pretty(self) {
            let p = dir.join("profile.part");
            let _ = std::fs::write(&p, t).and_then(|_| std::fs::rename(&p, dir.join("profile.json")));
        }
    }
    /// Takes in what this city has added. True when something new was won.
    pub fn learn(&mut self, g: &Game) -> bool {
        let mut new = false;
        for m in &g.extra.medals {
            if !self.medals.contains(&m.id) {
                self.medals.push(m.id.clone());
                new = true;
            }
        }
        if let (Some(s), Some(r)) = (g.extra.way.short(), &g.extra.result) {
            let better = self.best.get(s.id).is_none_or(|b| r.medal > b.1 || r.medal == b.1 && r.score != b.0 && (r.score < b.0) == s.measure.less());
            if better {
                self.best.insert(s.id.into(), (r.score, r.medal));
                new = true;
            }
        }
        new
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use lwr_city::ways::Outcome;
    use lwr_city::{Difficulty, Way};
    #[test]
    fn only_better_results_are_kept() {
        let mut g = Game::new_way(3, Difficulty::presets()[1].clone(), Default::default(), Way::Short("gridlock".into()));
        let mut p = Profile::default();
        for (score, medal, new) in [(1.6, 1, true), (1.8, 0, false), (1.5, 2, true), (1.52, 2, false), (1.45, 2, true)] {
            g.extra.result = Some(Outcome { score, medal });
            assert_eq!(p.learn(&g), new, "{score}");
        }
        assert_eq!(p.best["gridlock"], (1.45, 2));
    }
}
