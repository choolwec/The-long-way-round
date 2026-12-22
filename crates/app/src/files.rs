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

/// Endings the game gives to copies it makes by itself.
pub const AUTOMATIC: &str = " (automatic)";
pub const RESCUED: &str = " (rescued)";
pub const KEPT: &str = " (kept)";
/// Longest name a player can give.
pub const NAME_LENGTH: usize = 40;

/// A name that every system accepts for a file: what the player sees is what is stored.
pub fn safe(name: &str) -> String {
    let s: String = name.chars().filter(|c| c.is_alphanumeric() || " -_'".contains(*c)).take(NAME_LENGTH).collect();
    let s = s.split_whitespace().collect::<Vec<_>>().join(" ");
    let up = s.to_uppercase();
    let taken = ["CON", "PRN", "AUX", "NUL"].contains(&up.as_str()) || (up.len() == 4 && (up.starts_with("COM") || up.starts_with("LPT")));
    if s.is_empty() {
        "City".into()
    } else if taken {
        format!("{s} city")
    } else {
        s
    }
}
/// The city's own name, without the ending of an automatic or rescued copy. The first versions wrote these without brackets.
pub fn city_of(stem: &str) -> String {
    let mut s = stem;
    // Older copies that were set aside carry a number.
    if let Some((a, n)) = s.rsplit_once(" (kept ")
        && n.strip_suffix(')').is_some_and(|n| n.parse::<u32>().is_ok())
    {
        s = a;
    }
    while let Some(r) = [AUTOMATIC, RESCUED, KEPT, " automatic", " rescued"].iter().find_map(|e| s.strip_suffix(e)) {
        s = r;
    }
    s.to_string()
}
fn same(a: &str, b: &str) -> bool {
    a.to_lowercase() == b.to_lowercase()
}
/// What went wrong with a file, in plain words.
pub fn plain(e: &std::io::Error) -> String {
    use std::io::ErrorKind::*;
    match e.kind() {
        StorageFull | QuotaExceeded | FileTooLarge => "The disk is full.".into(),
        PermissionDenied | ReadOnlyFilesystem => "Windows does not allow the game to use that file or folder.".into(),
        NotFound => "The file or its folder is no longer there.".into(),
        IsADirectory | NotADirectory => "A folder is in the way.".into(),
        _ => e.to_string(),
    }
}
/// Writes beside the old file first, so a power cut cannot spoil both.
pub fn write_safely(p: &Path, b: &[u8]) -> Result<(), String> {
    if let Some(d) = p.parent() {
        let _ = std::fs::create_dir_all(d);
    }
    let t = p.with_extension("part");
    std::fs::write(&t, b).and_then(|_| std::fs::rename(&t, p)).map_err(|e| {
        let _ = std::fs::remove_file(&t);
        format!("The file could not be saved. {}", plain(&e))
    })
}
/// The start of a small text file; anything longer is not one of ours.
fn note(p: &Path) -> String {
    use std::io::Read;
    let mut b = vec![];
    let _ = std::fs::File::open(p).map(|f| f.take(600).read_to_end(&mut b));
    String::from_utf8_lossy(&b).lines().next().unwrap_or_default().chars().take(200).collect()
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
            .filter(|e| e.path().extension().is_some_and(|x| x.eq_ignore_ascii_case("lwr")) && e.path().is_file())
            .filter_map(|e| {
                let path = e.path();
                let about = note(&path.with_extension("txt"));
                Some(Saved { name: path.file_stem()?.to_string_lossy().into(), when: e.metadata().ok()?.modified().ok()?, about, path })
            })
            .collect();
        v.sort_by_key(|s| std::cmp::Reverse(s.when));
        v
    }
    /// Why the list of cities cannot be read, if it cannot.
    pub fn trouble(&self) -> Option<String> {
        std::fs::read_dir(self.root.join("Saves")).err().map(|e| format!("The folder of saved cities could not be opened. {}", plain(&e)))
    }
    /// Whether a city, or an automatic copy of one, already has this name.
    pub fn has_city(&self, name: &str) -> bool {
        self.saves().iter().any(|s| same(&city_of(&s.name), &safe(name)))
    }
    /// The name, with a number if a city has it already.
    pub fn unused(&self, name: &str) -> String {
        let all: Vec<String> = self.saves().iter().map(|s| city_of(&s.name)).collect();
        number(&safe(name), |n| all.iter().any(|a| same(a, n)))
    }
    pub fn about(g: &Game) -> String {
        if g.is_term() {
            format!("{}, {}, reputation {:.0}, {}", text::date(g.clock()), text::money(g.money.balance), g.reputation.score, g.difficulty.name)
        } else {
            format!("{}, {}, {}", g.extra.way.name(), text::date(g.clock()), g.difficulty.name)
        }
    }
    /// Which city it is and how far it has come: the second line beside a save.
    pub fn stamp(g: &Game) -> String {
        format!("{} {:.4}", g.seed, g.now())
    }
    /// Another city's file, or a later one of the same city, is set aside and not written over.
    fn set_aside(&self, p: &Path, stamp: &str) {
        let read = |t: &str| t.split_once(' ').and_then(|(a, b)| Some((a.to_string(), b.trim().parse::<f64>().ok()?)));
        let Some(new) = read(stamp).filter(|_| p.exists()) else { return };
        let old = std::fs::read_to_string(p.with_extension("txt")).ok().and_then(|t| read(t.lines().nth(1)?));
        if old.is_some_and(|o| o.0 == new.0 && o.1 <= new.1 + 0.001) {
            return;
        }
        let city = city_of(&p.file_stem().unwrap_or_default().to_string_lossy());
        let dir = self.root.join("Saves");
        let to = std::iter::once(dir.join(format!("{city}{KEPT}.lwr"))).chain((2..).map(|i| dir.join(format!("{city} (kept {i}).lwr")))).find(|q| !q.exists()).unwrap();
        if std::fs::rename(p, &to).is_ok() {
            let _ = std::fs::rename(p.with_extension("txt"), to.with_extension("txt"));
        }
    }
    /// `about` is one line for the player, then the stamp. Without a stamp whatever has the name is replaced.
    pub fn write_save(&self, name: &str, about: &str, bytes: &[u8]) -> Result<PathBuf, String> {
        let city = city_of(name);
        let p = self.root.join("Saves").join(format!("{}{}.lwr", safe(&city), &name[city.len()..]));
        if p.is_dir() {
            return Err("The file could not be saved. A folder is in the way.".into());
        }
        if let Some(s) = about.lines().nth(1) {
            self.set_aside(&p, s);
        }
        write_safely(&p, bytes)?;
        let _ = std::fs::write(p.with_extension("txt"), about);
        Ok(p)
    }
    /// Tries the folder of saved cities, to say why a save failed.
    pub fn why_not(&self) -> String {
        let p = self.root.join("Saves").join("try.tmp");
        let r = std::fs::write(&p, [0u8; 4096]);
        let _ = std::fs::remove_file(&p);
        r.err().map_or("The disk may be full, or another program may be using the file.".into(), |e| plain(&e))
    }
    pub fn delete_save(&self, s: &Saved) -> Result<(), String> {
        std::fs::remove_file(&s.path).map_err(|e| format!("{} could not be deleted. {}", s.name, plain(&e)))?;
        let _ = std::fs::remove_file(s.path.with_extension("txt"));
        Ok(())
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
        self.read_all::<Blueprint>("Designs").into_iter().filter(|b| b.sound()).collect()
    }
    pub fn write_design(&self, b: &Blueprint) -> Result<(), String> {
        let t = serde_json::to_string(b).map_err(|e| e.to_string())?;
        write_safely(&self.root.join("Designs").join(format!("{}.json", safe(&b.name))), t.as_bytes())
    }
    pub fn delete_design(&self, name: &str) -> Result<(), String> {
        std::fs::remove_file(self.root.join("Designs").join(format!("{}.json", safe(name)))).map_err(|e| format!("The design could not be deleted. {}", plain(&e)))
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

/// Reads settings field by field, so that one bad value does not lose the rest.
pub fn read_what_fits<T: Default + serde::Serialize + serde::de::DeserializeOwned>(text: &str) -> T {
    let text = text.trim_start_matches('\u{feff}');
    if let Ok(t) = serde_json::from_str(text) {
        return t;
    }
    let (Ok(serde_json::Value::Object(old)), Ok(mut good)) = (serde_json::from_str(text), serde_json::to_value(T::default())) else { return T::default() };
    for (k, v) in old {
        let mut next = good.clone();
        next[&k] = v;
        if serde_json::from_value::<T>(next.clone()).is_ok() {
            good = next;
        }
    }
    serde_json::from_value(good).unwrap_or_default()
}
/// `name`, or `name 2` and so on, whichever is free first.
pub fn number(name: &str, taken: impl Fn(&str) -> bool) -> String {
    let short: String = name.chars().take(NAME_LENGTH - 5).collect();
    std::iter::once(name.to_string()).chain((2..).map(|i| format!("{} {i}", short.trim_end()))).find(|n| !taken(n)).unwrap()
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
        assert_eq!(f.unused("my CITY onetwo"), "my CITY onetwo 2");
        // However long the name, the automatic copy is a file of its own.
        let long = "x".repeat(90);
        let a = f.write_save(&long, "", b"1").unwrap();
        let b = f.write_save(&format!("{long}{AUTOMATIC}"), "", b"2").unwrap();
        assert_ne!(a, b);
        assert_eq!(city_of(b.file_stem().unwrap().to_str().unwrap()), safe(&long));
        assert_eq!(city_of("two automatic automatic"), "two");
        assert_eq!(safe("nul"), "nul city");
        f.saves().iter().filter(|s| s.name.starts_with('x')).for_each(|s| f.delete_save(s).unwrap());
        f.delete_save(&s[0]).unwrap();
        // Going back to an old save must not cost the player the newer one.
        let auto = format!("Home{AUTOMATIC}");
        f.write_save(&auto, "later\n7 40.0", b"later").unwrap();
        f.write_save(&auto, "still later\n7 41.0", b"still later").unwrap();
        assert_eq!(f.saves().len(), 1);
        f.write_save(&auto, "earlier\n7 12.0", b"earlier").unwrap();
        f.write_save(&auto, "another city\n8 90.0", b"other").unwrap();
        let mut all: Vec<_> = f.saves().iter().map(|s| (s.name.clone(), std::fs::read(&s.path).unwrap())).collect();
        all.sort();
        assert_eq!(all, [("Home (automatic)".into(), b"other".to_vec()), ("Home (kept 2)".into(), b"earlier".to_vec()), ("Home (kept)".into(), b"still later".to_vec())]);
        assert!(all.iter().all(|a| city_of(&a.0) == "Home"));
        f.saves().iter().for_each(|s| f.delete_save(s).unwrap());
        assert!(f.saves().is_empty());
        std::fs::remove_dir_all(&f.root).unwrap();
    }
}
