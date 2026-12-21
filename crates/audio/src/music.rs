//! The order in which the player's own files are played. No sound is made here.
use lwr_core::Rng;
use std::path::{Path, PathBuf};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Repeat {
    Off,
    #[default]
    All,
    One,
}

#[derive(Default)]
pub struct Playlist {
    pub folder: Option<PathBuf>,
    pub tracks: Vec<PathBuf>,
    pub repeat: Repeat,
    /// Playing order, and where in it we are.
    order: Vec<usize>,
    at: Option<usize>,
    shuffle: bool,
    round: u64,
}

const KINDS: [&str; 4] = ["mp3", "ogg", "flac", "wav"];

pub fn title(p: &Path) -> String {
    p.file_stem().map(|s| s.to_string_lossy().replace('_', " ")).unwrap_or_default()
}

/// Music files in a folder and the folders inside it, in name order.
pub fn scan(dir: &Path) -> Vec<PathBuf> {
    fn walk(d: &Path, deep: u32, out: &mut Vec<PathBuf>) {
        let Ok(list) = std::fs::read_dir(d) else { return };
        for e in list.flatten() {
            let p = e.path();
            // Links are not followed, so a folder cannot contain itself.
            let Ok(t) = e.file_type() else { continue };
            if t.is_dir() && deep > 0 {
                walk(&p, deep - 1, out);
            } else if t.is_file() && p.extension().is_some_and(|x| KINDS.contains(&x.to_string_lossy().to_lowercase().as_str())) && out.len() < 20_000 {
                out.push(p);
            }
        }
    }
    let mut v = vec![];
    walk(dir, 5, &mut v);
    v.sort_by_cached_key(|p| p.to_string_lossy().to_lowercase());
    v
}

impl Playlist {
    pub fn open(&mut self, dir: PathBuf) {
        self.tracks = scan(&dir);
        self.folder = Some(dir);
        self.at = None;
        self.arrange(None);
    }
    /// The track being played, as an index into `tracks`.
    pub fn now(&self) -> Option<usize> {
        self.at.map(|a| self.order[a])
    }
    pub fn shuffled(&self) -> bool {
        self.shuffle
    }
    pub fn set_shuffle(&mut self, on: bool) {
        if self.shuffle != on {
            self.shuffle = on;
            self.arrange(self.now());
        }
    }
    /// Makes a new order. `first` stays where it is being played.
    fn arrange(&mut self, first: Option<usize>) {
        self.order = (0..self.tracks.len()).collect();
        if self.shuffle {
            self.round += 1;
            let clock = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(1, |d| d.as_nanos() as u64);
            Rng::new(clock ^ self.round).shuffle(&mut self.order);
            if let Some(f) = first {
                let k = self.order.iter().position(|x| *x == f).unwrap();
                self.order.swap(0, k);
            }
        }
        self.at = first.map(|f| self.order.iter().position(|x| *x == f).unwrap());
    }
    pub fn jump(&mut self, track: usize) -> bool {
        self.at = self.order.iter().position(|x| *x == track).or(self.at);
        track < self.tracks.len()
    }
    /// Moves on or back. `ended` is true when the track ran out by itself. False when there is nothing more to play.
    pub fn step(&mut self, by: i32, ended: bool) -> bool {
        let n = self.order.len();
        if n == 0 {
            return false;
        }
        let Some(a) = self.at else {
            self.at = Some(0);
            return true;
        };
        if ended && self.repeat == Repeat::One {
            return true;
        }
        let to = a as i64 + by as i64;
        if to >= n as i64 {
            if ended && self.repeat == Repeat::Off {
                return false;
            }
            let last = self.order[a];
            if self.shuffle {
                self.arrange(None);
                // Not the same track twice running.
                if n > 1 && self.order[0] == last {
                    self.order.swap(0, n - 1);
                }
            }
            self.at = Some(0);
        } else {
            self.at = Some(to.rem_euclid(n as i64) as usize);
        }
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn list(n: usize) -> Playlist {
        let mut p = Playlist { tracks: (0..n).map(|i| format!("{i}.mp3").into()).collect(), ..Default::default() };
        p.arrange(None);
        p
    }
    #[test]
    fn plays_through_and_repeats() {
        let mut p = list(3);
        let mut seen = vec![];
        for _ in 0..5 {
            assert!(p.step(1, true));
            seen.push(p.now().unwrap());
        }
        assert_eq!(seen, [0, 1, 2, 0, 1]);
        p.repeat = Repeat::One;
        p.step(1, true);
        assert_eq!(p.now(), Some(1));
        p.repeat = Repeat::Off;
        assert!(p.step(1, true));
        assert!(!p.step(1, true));
        p.step(-1, false);
        assert_eq!(p.now(), Some(1));
    }
    #[test]
    fn shuffle_plays_every_track_once_a_round() {
        let mut p = list(20);
        p.jump(7);
        p.set_shuffle(true);
        assert_eq!(p.now(), Some(7), "turning shuffle on does not change the track");
        let mut seen = vec![7];
        for _ in 0..19 {
            p.step(1, true);
            seen.push(p.now().unwrap());
        }
        let last = *seen.last().unwrap();
        seen.sort();
        assert_eq!(seen, (0..20).collect::<Vec<_>>());
        p.step(1, true);
        assert_ne!(p.now(), Some(last));
        p.set_shuffle(false);
        let n = p.now().unwrap();
        p.step(1, false);
        assert_eq!(p.now(), Some((n + 1) % 20));
    }
    #[test]
    fn an_empty_folder_is_harmless() {
        let mut p = list(0);
        assert!(!p.step(1, false) && !p.jump(0) && p.now().is_none());
        p.set_shuffle(true);
    }
    #[test]
    fn finds_music_in_folders_inside() {
        let d = std::env::temp_dir().join(format!("lwr-music-{}", std::process::id()));
        std::fs::create_dir_all(d.join("b/c")).unwrap();
        for f in ["Two.MP3", "b/one.ogg", "b/c/three.flac", "cover.jpg", "four.wav"] {
            std::fs::write(d.join(f), b"x").unwrap();
        }
        let t: Vec<_> = scan(&d).iter().map(|p| title(p)).collect();
        std::fs::remove_dir_all(&d).unwrap();
        assert_eq!(t, ["three", "one", "four", "Two"]);
    }
}
