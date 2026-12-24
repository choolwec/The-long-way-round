//! The player's preferences, kept in a small text file next to the saved games.
use egui::Key;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

macro_rules! actions {
    ($($name:ident = $key:ident $(+ $ctrl:ident)?, $text:literal;)*) => {
        /// Everything that can be given a key.
        #[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
        pub enum Act { $($name),* }
        impl Act {
            pub const ALL: &[Act] = &[$(Act::$name),*];
            pub fn text(self) -> &'static str { match self { $(Act::$name => $text),* } }
            fn usual(self) -> Bind { match self { $(Act::$name => Bind { key: Key::$key, ctrl: actions!(@ $($ctrl)?) }),* } }
        }
    };
    (@ ctrl) => { true };
    (@) => { false };
}
actions! {
    Forward = W, "Move forwards";
    Back = S, "Move backwards";
    Left = A, "Move left";
    Right = D, "Move right";
    TurnLeft = Q, "Turn left";
    TurnRight = E, "Turn right";
    TiltUp = T, "Tilt up";
    TiltDown = G, "Tilt down";
    Pause = Space, "Pause or carry on";
    Speed1 = Num1, "Normal speed";
    Speed2 = Num2, "Double speed";
    Speed3 = Num3, "Four times speed";
    Inspect = Escape, "Look around (put the tool down)";
    Road = R, "Build roads";
    Junction = J, "Place a junction";
    Change = U, "Change a road's type";
    Move = M, "Move a junction";
    Demolish = X, "Demolish";
    Transit = B, "Buses";
    Designs = P, "Saved designs";
    Undo = Z + ctrl, "Undo";
    Redo = Y + ctrl, "Redo";
    Raise = PageUp, "Raise the road";
    Lower = PageDown, "Lower the road";
    PickRoad = I, "Pick up a road's type";
    SpinLeft = Comma, "Turn the junction left";
    SpinRight = Period, "Turn the junction right";
    OverlayFlow = F1, "Overlay: traffic";
    OverlaySpeed = F2, "Overlay: speed";
    OverlayDelay = F3, "Overlay: time lost";
    OverlayLanes = F4, "Overlay: lane use";
    OverlayCity = F5, "Overlay: areas";
    OverlayOff = F6, "Overlays off";
    Notices = N, "Notices";
    Briefs = K, "Briefs";
    Money = L, "Budget";
    Follow = F, "Follow the chosen vehicle";
    Map = V, "Show or hide the small map";
    Find = F + ctrl, "Find a road or place";
    Centre = Home, "Go to the city centre";
    Hide = H, "Hide the interface";
    Picture = F12, "Save a picture";
    QuickSave = F9, "Quick save";
    MusicPlay = F7, "Music: play or pause";
    MusicNext = F8, "Music: next track";
    MusicPrevious = Backslash, "Music: previous track";
    Full = F11, "Full screen";
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Bind {
    pub key: Key,
    pub ctrl: bool,
}
impl Bind {
    pub fn text(self) -> String {
        format!("{}{}", if self.ctrl { "Ctrl+" } else { "" }, self.key.name())
    }
}
impl Serialize for Bind {
    fn serialize<S: serde::Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&self.text())
    }
}
impl<'de> Deserialize<'de> for Bind {
    fn deserialize<D: serde::Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        let s = String::deserialize(d)?;
        let (ctrl, k) = s.strip_prefix("Ctrl+").map_or((false, s.as_str()), |k| (true, k));
        Key::from_name(k).map(|key| Bind { key, ctrl }).ok_or_else(|| serde::de::Error::custom("unknown key"))
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Preset {
    /// Smooth first: draws at 720 lines and scales up.
    #[default]
    Feel,
    Balanced,
    Look,
}
impl Preset {
    pub const ALL: [Self; 3] = [Self::Feel, Self::Balanced, Self::Look];
    pub fn name(self) -> &'static str {
        ["Feel first", "Balanced", "Look first"][self as usize]
    }
    pub fn text(self) -> &'static str {
        ["Smoothest movement. Draws at 720 lines and sharpens up to your screen.", "Draws at 810 lines.", "Sharpest picture. Draws at 900 lines with finer shadows."][self as usize]
    }
    pub fn lines(self) -> f32 {
        [720.0, 810.0, 900.0][self as usize]
    }
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Palette {
    /// Blue to yellow to dark red; told apart by people with any common colour blindness.
    #[default]
    Safe,
    /// Green, amber, red.
    Lights,
    /// One colour, pale to dark.
    Single,
}
impl Palette {
    pub const ALL: [Self; 3] = [Self::Safe, Self::Lights, Self::Single];
    pub fn name(self) -> &'static str {
        ["Blue to red (suits colour-blind players)", "Traffic lights", "One colour, light to dark"][self as usize]
    }
    /// 0 is good, 1 is bad.
    pub fn at(self, x: f32) -> [u8; 3] {
        let k: [[f32; 3]; 5] = match self {
            Self::Safe => [[56.0, 120.0, 190.0], [120.0, 185.0, 215.0], [250.0, 235.0, 160.0], [245.0, 150.0, 70.0], [165.0, 25.0, 45.0]],
            Self::Lights => [[40.0, 165.0, 85.0], [140.0, 200.0, 80.0], [250.0, 215.0, 70.0], [245.0, 135.0, 50.0], [210.0, 35.0, 40.0]],
            Self::Single => [[225.0, 235.0, 245.0], [165.0, 195.0, 225.0], [105.0, 150.0, 205.0], [55.0, 95.0, 175.0], [25.0, 40.0, 110.0]],
        };
        let x = x.clamp(0.0, 1.0) * 4.0;
        let i = (x as usize).min(3);
        std::array::from_fn(|c| (k[i][c] + (k[i + 1][c] - k[i][c]) * (x - i as f32)) as u8)
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    pub preset: Preset,
    /// Lets the game draw at a lower resolution when it cannot keep up.
    pub adapt: bool,
    pub shadows: bool,
    /// Draws the detailed models. Read when the game starts.
    pub detailed: bool,
    pub full_screen: bool,
    pub vsync: bool,
    pub text_size: f32,
    pub palette: Palette,
    /// No camera glide, swaying or moving people.
    pub calm: bool,
    pub strong_contrast: bool,
    /// Keeps the light at midday.
    pub always_day: bool,
    pub edge_scroll: bool,
    pub pan_speed: f32,
    pub zoom_speed: f32,
    pub flip_zoom: bool,
    /// Two fingers sideways turn the view the other way.
    pub flip_turn: bool,
    pub effects: f32,
    pub city_sound: f32,
    pub music: f32,
    pub music_folder: Option<PathBuf>,
    pub shuffle: bool,
    /// 0 off, 1 all, 2 one.
    pub repeat: u8,
    /// Minutes of play between automatic saves; 0 turns them off.
    pub autosave: u32,
    pub max_vehicles: u32,
    pub pause_on_urgent: bool,
    pub tutorial_done: bool,
    /// Starts the game without the launcher.
    pub skip_launcher: bool,
    pub launcher_returns: bool,
    /// Plays the game's own soundtrack when no folder has been chosen.
    pub soundtrack: bool,
    pub keys: BTreeMap<Act, Bind>,
    /// Views kept under number keys, by city and number.
    pub views: BTreeMap<String, [f32; 5]>,
}
impl Default for Settings {
    fn default() -> Self {
        Self {
            preset: Preset::default(),
            adapt: true,
            shadows: true,
            detailed: true,
            full_screen: true,
            vsync: true,
            text_size: 1.0,
            palette: Palette::default(),
            calm: false,
            strong_contrast: false,
            always_day: false,
            edge_scroll: false,
            pan_speed: 1.0,
            zoom_speed: 1.0,
            flip_zoom: false,
            flip_turn: false,
            effects: 0.7,
            city_sound: 0.5,
            music: 0.5,
            music_folder: None,
            shuffle: false,
            repeat: 1,
            autosave: 5,
            max_vehicles: 10_000,
            pause_on_urgent: false,
            tutorial_done: false,
            skip_launcher: false,
            launcher_returns: false,
            soundtrack: true,
            keys: Default::default(),
            views: Default::default(),
        }
    }
}
impl Settings {
    pub fn load(dir: &Path) -> Self {
        let mut s: Self = std::fs::read_to_string(dir.join("settings.json")).map_or_else(|_| Self::default(), |t| crate::files::read_what_fits(&t));
        s.text_size = s.text_size.clamp(0.7, 2.0);
        s.max_vehicles = s.max_vehicles.clamp(2_000, 20_000);
        s
    }
    /// The simplest picture there is, for when something is wrong. Lasts until the settings are changed again.
    pub fn safe(&mut self) {
        self.detailed = false;
        (self.preset, self.adapt, self.shadows, self.full_screen, self.vsync, self.max_vehicles) = (Preset::Feel, true, false, false, true, 5_000);
    }
    pub fn save(&self, dir: &Path) {
        if let Ok(t) = serde_json::to_string_pretty(self) {
            let _ = crate::files::write_safely(&dir.join("settings.json"), t.as_bytes());
        }
    }
    pub fn key(&self, a: Act) -> Bind {
        self.keys.get(&a).copied().unwrap_or_else(|| a.usual())
    }
    /// Gives an action a key. Whatever had that key before gets the old one.
    pub fn bind(&mut self, a: Act, b: Bind) {
        let old = self.key(a);
        if let Some(other) = Act::ALL.iter().copied().find(|o| *o != a && self.key(*o) == b) {
            self.keys.insert(other, old);
        }
        self.keys.insert(a, b);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn keys_start_out_different_and_swap() {
        let mut s = Settings::default();
        for (i, a) in Act::ALL.iter().enumerate() {
            for b in &Act::ALL[i + 1..] {
                assert_ne!(s.key(*a), s.key(*b), "{a:?} {b:?}");
            }
        }
        let (r, j) = (s.key(Act::Road), s.key(Act::Junction));
        s.bind(Act::Road, j);
        assert_eq!((s.key(Act::Road), s.key(Act::Junction)), (j, r));
        let t: Settings = serde_json::from_str(&serde_json::to_string(&s).unwrap()).unwrap();
        assert_eq!(s, t);
    }
    #[test]
    fn a_file_with_gaps_still_loads() {
        let s: Settings = serde_json::from_str("{\"music\":0.2}").unwrap();
        assert_eq!((s.music, s.max_vehicles), (0.2, 10_000));
    }
}
