//! Logo, pictures and the words that go with them.
use egui::{Color32, ColorImage, Context, Id, Rect, TextureHandle, pos2, vec2};
use serde::Deserialize;
use std::sync::OnceLock;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Art {
    Logo,
    Icon,
    Dusk,
    Streets,
    River,
}
impl Art {
    fn bytes(self) -> &'static [u8] {
        match self {
            Self::Logo => include_bytes!("../assets/brand/logo.png"),
            Self::Icon => include_bytes!("../assets/brand/icon256.png"),
            Self::Dusk => include_bytes!("../assets/brand/art1.png"),
            Self::Streets => include_bytes!("../assets/brand/art2.png"),
            Self::River => include_bytes!("../assets/brand/art3.png"),
        }
    }
}
/// Unpacks a PNG into plain colours.
pub fn unpack(b: &[u8]) -> ([usize; 2], Vec<u8>) {
    let mut d = png::Decoder::new(std::io::Cursor::new(b));
    d.set_transformations(png::Transformations::EXPAND | png::Transformations::ALPHA | png::Transformations::STRIP_16);
    let mut r = d.read_info().expect("picture");
    let mut v = vec![0; r.output_buffer_size().expect("picture size")];
    let i = r.next_frame(&mut v).expect("picture");
    v.truncate(i.buffer_size());
    if i.color_type == png::ColorType::GrayscaleAlpha {
        v = v.chunks(2).flat_map(|p| [p[0], p[0], p[0], p[1]]).collect();
    }
    ([i.width as usize, i.height as usize], v)
}
/// The picture as a texture, read once.
pub fn picture(ctx: &Context, a: Art) -> TextureHandle {
    let id = Id::unique(("art", a));
    if let Some(t) = ctx.data(|d| d.get_temp::<TextureHandle>(id)) {
        return t;
    }
    let (size, px) = unpack(a.bytes());
    let t = ctx.load_texture(format!("{a:?}"), ColorImage::from_rgba_unmultiplied(size, &px), egui::TextureOptions::LINEAR);
    ctx.data_mut(|d| d.insert_temp(id, t.clone()));
    t
}
/// The part of a picture that fills a space without stretching, moved and enlarged a little over time.
pub fn cover(size: egui::Vec2, into: egui::Vec2, t: f32) -> Rect {
    let k = (size.x / into.x).min(size.y / into.y) * (0.98 - 0.06 * t);
    let part = vec2(into.x * k / size.x, into.y * k / size.y);
    let spare = vec2(1.0, 1.0) - part;
    Rect::from_min_size(pos2(spare.x * (0.5 + (t - 0.5) * 0.6), spare.y * 0.5), part)
}
pub fn backdrop(ctx: &Context, p: &egui::Painter, r: Rect, a: Art, t: f32, light: f32) {
    let x = picture(ctx, a);
    p.image(x.id(), r, cover(x.resolution_vec2(), r.size(), t), Color32::WHITE.gamma_multiply(light));
}

#[derive(Clone, Debug, Deserialize)]
pub struct News {
    pub title: String,
    pub date: String,
    pub text: String,
}
pub fn news() -> &'static [News] {
    static D: OnceLock<Vec<News>> = OnceLock::new();
    D.get_or_init(|| serde_json::from_str(include_str!("../assets/news.json")).expect("news.json"))
}

pub const CREDITS: &[(&str, &[&str])] = &[
    ("Idea and direction", &["The player this game was made for"]),
    ("Design, programming and artwork", &["Claude, by Anthropic"]),
    ("Music", &["The Long Way Round", "Before the Rush", "Minibus to Westbank", "Green Wave", "Rain on the Flyover", "Everybody Home", "Written and played for this game, by arithmetic"]),
    ("Made with", &["The Rust programming language", "wgpu for drawing", "egui for windows and buttons", "winit, rodio, rayon, glam and serde", "NSIS for the installer"]),
    ("Lettering", &["Inter, by Rasmus Andersson", "Barlow, by Jeremy Tribby", "Both under the SIL Open Font License"]),
    ("With thanks to", &["Everyone who has ever let somebody merge", "Minibus drivers, who know every short cut", "The lollipop ladies and gentlemen", "You, for taking the long way round"]),
    ("", &["Every person, place and vehicle in this game is made up.", "Any likeness to a real queue is to be expected."]),
];
