//! Sound: made-up effects, the hum of the city and the player's own music folder.
//!
//! Everything runs on one thread of its own. Without a sound device the game simply stays silent.
pub mod music;
pub mod synth;

use music::{Playlist, Repeat};
use rodio::{Player, Source, buffer::SamplesBuffer};
use std::path::PathBuf;
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
pub use synth::{Effect, Loop};

/// What the music window shows.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Status {
    pub device: bool,
    pub folder: Option<PathBuf>,
    pub tracks: Arc<Vec<String>>,
    /// Index into `tracks`.
    pub now: Option<usize>,
    pub playing: bool,
    pub at: Duration,
    pub length: Option<Duration>,
    pub shuffle: bool,
    pub repeat: Repeat,
    /// Why the last file could not be played, in plain words.
    pub trouble: Option<String>,
}

enum Order {
    Effect(Effect, f32),
    Level(Loop, f32),
    Effects(f32),
    Music(f32),
    Folder(PathBuf),
    Play(usize),
    Toggle,
    Next,
    Previous,
    Shuffle(bool),
    Repeat(Repeat),
    Seek(Duration),
}

/// Handle used by the rest of the game. Calls return at once.
#[derive(Clone)]
pub struct Audio {
    to: Sender<Order>,
    status: Arc<Mutex<Status>>,
}
impl Audio {
    pub fn start() -> Self {
        Self::launch(true)
    }
    /// Keeps the playlist working without opening a sound device.
    pub fn silent() -> Self {
        Self::launch(false)
    }
    fn launch(sound: bool) -> Self {
        let (to, from) = channel();
        let status = Arc::new(Mutex::new(Status::default()));
        let s = status.clone();
        std::thread::Builder::new().name("sound".into()).spawn(move || Desk::new(sound, s).run(from)).expect("sound thread");
        Self { to, status }
    }
    fn send(&self, o: Order) {
        let _ = self.to.send(o);
    }
    pub fn status(&self) -> Status {
        self.status.lock().unwrap().clone()
    }
    pub fn effect(&self, e: Effect) {
        self.send(Order::Effect(e, 1.0));
    }
    /// An effect heard from a distance; `loud` is 0 to 1.
    pub fn effect_at(&self, e: Effect, loud: f32) {
        self.send(Order::Effect(e, loud));
    }
    /// Sets how loud a background sound should become; it gets there gradually.
    pub fn level(&self, l: Loop, loud: f32) {
        self.send(Order::Level(l, loud));
    }
    pub fn effects_volume(&self, v: f32) {
        self.send(Order::Effects(v));
    }
    pub fn music_volume(&self, v: f32) {
        self.send(Order::Music(v));
    }
    pub fn folder(&self, p: PathBuf) {
        self.send(Order::Folder(p));
    }
    pub fn play(&self, track: usize) {
        self.send(Order::Play(track));
    }
    pub fn toggle(&self) {
        self.send(Order::Toggle);
    }
    pub fn next(&self) {
        self.send(Order::Next);
    }
    pub fn previous(&self) {
        self.send(Order::Previous);
    }
    pub fn shuffle(&self, on: bool) {
        self.send(Order::Shuffle(on));
    }
    pub fn repeat(&self, r: Repeat) {
        self.send(Order::Repeat(r));
    }
    pub fn seek(&self, at: Duration) {
        self.send(Order::Seek(at));
    }
}

struct Voice {
    player: Player,
    goal: f32,
    now: f32,
}
/// The thread's own things.
struct Desk {
    status: Arc<Mutex<Status>>,
    device: Option<rodio::MixerDeviceSink>,
    bank: Vec<Arc<[f32]>>,
    loops: Vec<Option<Voice>>,
    music: Option<Player>,
    list: Playlist,
    effects: f32,
    volume: f32,
    playing: bool,
    length: Option<Duration>,
    trouble: Option<String>,
    recent: Vec<(Effect, Instant)>,
}

fn sound(samples: &Arc<[f32]>) -> SamplesBuffer {
    SamplesBuffer::new(1.try_into().unwrap(), synth::RATE.try_into().unwrap(), samples.to_vec())
}

impl Desk {
    fn new(sound: bool, status: Arc<Mutex<Status>>) -> Self {
        let device = sound.then(|| rodio::DeviceSinkBuilder::open_default_sink().ok()).flatten().map(|mut d| {
            d.log_on_drop(false);
            d
        });
        let bank = if device.is_some() { Effect::ALL.iter().map(|e| synth::effect(*e).into()).collect() } else { vec![] };
        Self { status, device, bank, loops: Loop::ALL.iter().map(|_| None).collect(), music: None, list: Playlist::default(), effects: 0.7, volume: 0.5, playing: false, length: None, trouble: None, recent: vec![] }
    }
    fn run(mut self, from: Receiver<Order>) {
        loop {
            match from.recv_timeout(Duration::from_millis(50)) {
                Ok(o) => {
                    self.obey(o);
                    while let Ok(o) = from.try_recv() {
                        self.obey(o);
                    }
                }
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => return,
            }
            self.tick();
        }
    }
    fn obey(&mut self, o: Order) {
        match o {
            Order::Effect(e, loud) => {
                // The same sound many times at once is only noise.
                self.recent.retain(|r| r.1.elapsed() < Duration::from_millis(60));
                if self.recent.iter().any(|r| r.0 == e) || self.recent.len() > 5 {
                    return;
                }
                self.recent.push((e, Instant::now()));
                if let Some(d) = &self.device {
                    d.mixer().add(sound(&self.bank[e as usize]).amplify(loud.clamp(0.0, 1.0) * self.effects));
                }
            }
            Order::Level(l, loud) => {
                if self.loops[l as usize].is_none() && loud > 0.0 {
                    if let Some(d) = &self.device {
                        let player = Player::connect_new(d.mixer());
                        player.set_volume(0.0);
                        player.append(sound(&synth::background(l).into()).repeat_infinite());
                        self.loops[l as usize] = Some(Voice { player, goal: 0.0, now: 0.0 });
                    }
                }
                if let Some(v) = &mut self.loops[l as usize] {
                    v.goal = loud.clamp(0.0, 1.0);
                }
            }
            Order::Effects(v) => self.effects = v.clamp(0.0, 1.0),
            Order::Music(v) => {
                self.volume = v.clamp(0.0, 1.0);
                if let Some(m) = &self.music {
                    m.set_volume(self.volume);
                }
            }
            Order::Folder(p) => {
                self.halt();
                self.list.open(p);
                self.trouble = self.list.tracks.is_empty().then(|| "No MP3, OGG, FLAC or WAV files were found in that folder.".into());
            }
            Order::Play(k) => {
                if self.list.jump(k) {
                    self.begin();
                }
            }
            Order::Toggle => match &self.music {
                Some(m) if self.playing => {
                    m.pause();
                    self.playing = false;
                }
                Some(m) => {
                    m.play();
                    self.playing = true;
                }
                None => {
                    if self.list.now().is_some() || self.list.step(1, false) {
                        self.begin();
                    }
                }
            },
            Order::Next => {
                if self.list.step(1, false) {
                    self.begin();
                }
            }
            Order::Previous => {
                // Early in a track goes back one; later starts it again.
                let late = self.music.as_ref().is_some_and(|m| m.get_pos() > Duration::from_secs(4));
                if late || self.list.step(-1, false) {
                    self.begin();
                }
            }
            Order::Shuffle(on) => self.list.set_shuffle(on),
            Order::Repeat(r) => self.list.repeat = r,
            Order::Seek(at) => {
                if let Some(m) = &self.music {
                    let _ = m.try_seek(at);
                }
            }
        }
    }
    fn halt(&mut self) {
        if let Some(m) = self.music.take() {
            m.stop();
        }
        self.playing = false;
        self.length = None;
    }
    /// Starts the current track, moving past files that cannot be read.
    fn begin(&mut self) {
        for _ in 0..self.list.tracks.len().min(25) {
            self.halt();
            let Some(k) = self.list.now() else { return };
            let path = self.list.tracks[k].clone();
            let Some(d) = &self.device else {
                self.playing = true;
                return;
            };
            let opened = std::fs::File::open(&path).map_err(|e| e.to_string()).and_then(|f| rodio::Decoder::try_from(f).map_err(|e| e.to_string()));
            match opened {
                Ok(s) => {
                    self.length = s.total_duration();
                    let m = Player::connect_new(d.mixer());
                    m.set_volume(self.volume);
                    m.append(s);
                    self.music = Some(m);
                    self.playing = true;
                    return;
                }
                Err(e) => {
                    self.trouble = Some(format!("{} could not be played: {e}", music::title(&path)));
                    if !self.list.step(1, false) {
                        return;
                    }
                }
            }
        }
    }
    fn tick(&mut self) {
        for v in self.loops.iter_mut().flatten() {
            let goal = v.goal * self.effects;
            v.now += (goal - v.now) * 0.12;
            v.player.set_volume(v.now * 0.6);
        }
        if self.playing && self.music.as_ref().is_some_and(|m| m.empty()) {
            if self.list.step(1, true) {
                self.begin();
            } else {
                self.halt();
            }
        }
        let mut s = self.status.lock().unwrap();
        s.device = self.device.is_some();
        if s.folder != self.list.folder || s.tracks.len() != self.list.tracks.len() {
            s.folder = self.list.folder.clone();
            s.tracks = Arc::new(self.list.tracks.iter().map(|p| music::title(p)).collect());
        }
        s.now = self.list.now();
        s.playing = self.playing;
        s.at = self.music.as_ref().map_or(Duration::ZERO, |m| m.get_pos());
        s.length = self.length;
        s.shuffle = self.list.shuffled();
        s.repeat = self.list.repeat;
        s.trouble = self.trouble.clone();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn works_without_a_device() {
        let a = Audio::silent();
        a.effect(Effect::Click);
        a.level(Loop::Rain, 1.0);
        a.next();
        let d = std::env::temp_dir().join(format!("lwr-desk-{}", std::process::id()));
        std::fs::create_dir_all(&d).unwrap();
        std::fs::write(d.join("a_song.mp3"), b"x").unwrap();
        a.folder(d.clone());
        a.toggle();
        std::thread::sleep(Duration::from_millis(400));
        let s = a.status();
        std::fs::remove_dir_all(&d).unwrap();
        assert_eq!((s.device, s.now, s.playing, s.tracks[0].as_str()), (false, Some(0), true, "a song"));
    }
}
