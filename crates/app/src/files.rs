//! Folders, saved games, saved designs and pictures.
use lwr_city::Game;
use lwr_core::text;
use lwr_world::RoadType;
use lwr_world::edit::Blueprint;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const NAME: &str = "The Long Way Round";

#[derive(Clone, Debug)]
pub struct Files {
    pub root: PathBuf,
}
#[derive(Clone, Debug)]
pub struct Saved {
    pub path: PathBuf,
    pub name: String,
    pub when: SystemTime,
    /// One line about the city, kept beside the save.
    pub about: String,
}

fn safe(name: &str) -> String {
    let s: String = name.chars().filter(|c| c.is_alphanumeric() || " -_".contains(*c)).take(60).collect();
    let s = s.trim().to_string();
    if s.is_empty() { "City".into() } else { s }
}
/// Writes beside the old file first, so a power cut cannot spoil both.
fn write_safely(p: &Path, b: &[u8]) -> Result<(), String> {
    let t = p.with_extension("part");
    std::fs::write(&t, b).and_then(|_| std::fs::rename(&t, p)).map_err(|e| format!("The file could not be written: {e}"))
}

impl Files {
    pub fn find() -> Self {
        let base = std::env::var_os("LWR_HOME").map(PathBuf::from).or_else(|| std::env::var_os("APPDATA").map(|p| PathBuf::from(p).join(NAME))).or_else(|| std::env::var_os("HOME").map(|p| PathBuf::from(p).join(".local/share").join(NAME)));
        Self::at(base.unwrap_or_else(|| PathBuf::from(NAME)))
    }
    pub fn at(root: PathBuf) -> Self {
        for d in ["Saves", "Designs", "Roads", "Pictures"] {
            let _ = std::fs::create_dir_all(root.join(d));
        }
        Self { root }
    }
    /// The game's own music, beside the program.
    pub fn soundtrack() -> Option<PathBuf> {
        let d = std::env::current_exe().ok()?.parent()?.join("Soundtrack");
        d.is_dir().then_some(d)
    }
    pub fn saves(&self) -> Vec<Saved> {
        let mut v: Vec<Saved> = std::fs::read_dir(self.root.join("Saves"))
            .into_iter()
            .flatten()
            .flatten()
            .filter(|e| e.path().extension().is_some_and(|x| x == "lwr"))
            .filter_map(|e| {
                let path = e.path();
                let about = std::fs::read_to_string(path.with_extension("txt")).unwrap_or_default();
                Some(Saved { name: path.file_stem()?.to_string_lossy().into(), when: e.metadata().ok()?.modified().ok()?, about, path })
            })
            .collect();
        v.sort_by_key(|s| std::cmp::Reverse(s.when));
        v
    }
    pub fn about(g: &Game) -> String {
        if g.is_term() {
            format!("{}, {}, reputation {:.0}, {}", text::date(g.clock()), text::money(g.money.balance), g.reputation.score, g.difficulty.name)
        } else {
            format!("{}, {}, {}", g.extra.way.name(), text::date(g.clock()), g.difficulty.name)
        }
    }
    pub fn write_save(&self, name: &str, about: &str, bytes: &[u8]) -> Result<PathBuf, String> {
        let p = self.root.join("Saves").join(format!("{}.lwr", safe(name)));
        write_safely(&p, bytes)?;
        let _ = std::fs::write(p.with_extension("txt"), about);
        Ok(p)
    }
    pub fn delete_save(&self, s: &Saved) {
        let _ = std::fs::remove_file(&s.path);
        let _ = std::fs::remove_file(s.path.with_extension("txt"));
    }
    pub fn next_picture(&self) -> PathBuf {
        let d = self.root.join("Pictures");
        (1..).map(|i| d.join(format!("Picture {i:03}.png"))).find(|p| !p.exists()).unwrap()
    }

    fn read_all<T: serde::de::DeserializeOwned>(&self, dir: &str) -> Vec<T> {
        let mut p: Vec<PathBuf> = std::fs::read_dir(self.root.join(dir)).into_iter().flatten().flatten().map(|e| e.path()).filter(|p| p.extension().is_some_and(|x| x == "json")).collect();
        p.sort();
        p.iter().filter_map(|p| serde_json::from_str(&std::fs::read_to_string(p).ok()?).ok()).collect()
    }
    pub fn designs(&self) -> Vec<Blueprint> {
        self.read_all("Designs")
    }
    pub fn write_design(&self, b: &Blueprint) -> Result<(), String> {
        let t = serde_json::to_string(b).map_err(|e| e.to_string())?;
        write_safely(&self.root.join("Designs").join(format!("{}.json", safe(&b.name))), t.as_bytes())
    }
    pub fn delete_design(&self, name: &str) {
        let _ = std::fs::remove_file(self.root.join("Designs").join(format!("{}.json", safe(name))));
    }
    /// The player's own road types.
    pub fn roads(&self) -> Vec<RoadType> {
        self.read_all::<RoadType>("Roads").into_iter().filter(|r| r.custom && r.validate().is_ok()).collect()
    }
    pub fn write_road(&self, r: &RoadType) -> Result<(), String> {
        let t = serde_json::to_string(r).map_err(|e| e.to_string())?;
        write_safely(&self.root.join("Roads").join(format!("{}.json", safe(&r.id))), t.as_bytes())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn saves_are_listed_and_deleted() {
        let f = Files::at(std::env::temp_dir().join(format!("lwr-files-{}", std::process::id())));
        f.write_save("My city: one/two", "about it", b"abc").unwrap();
        let s = f.saves();
        assert_eq!((s.len(), s[0].name.as_str(), s[0].about.as_str()), (1, "My city onetwo", "about it"));
        f.delete_save(&s[0]);
        assert!(f.saves().is_empty());
        std::fs::remove_dir_all(&f.root).unwrap();
    }
}
