//! Camera, sun and sky colours.
use glam::{Mat4, Vec2, Vec3, Vec4, vec2, vec3};
use lwr_core::Weather;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Camera {
    /// Point on the ground being looked at.
    pub target: Vec3,
    /// Direction of view: 0 looks north, turning anticlockwise.
    pub yaw: f32,
    /// 0 is level, 90 degrees looks straight down.
    pub pitch: f32,
    pub distance: f32,
}
pub const FOV: f32 = 0.78;
static LENS: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
/// Another angle of view, for filming.
pub fn lens(angle: f32) {
    LENS.store(angle.to_bits(), std::sync::atomic::Ordering::Relaxed);
}
pub fn fov() -> f32 {
    let v = f32::from_bits(LENS.load(std::sync::atomic::Ordering::Relaxed));
    if v > 0.0 { v } else { FOV }
}
impl Default for Camera {
    fn default() -> Self {
        Self { target: Vec3::ZERO, yaw: 0.0, pitch: 0.75, distance: 420.0 }
    }
}
impl Camera {
    pub fn forward(&self) -> Vec3 {
        let (s, c) = self.yaw.sin_cos();
        let (sp, cp) = self.pitch.sin_cos();
        vec3(-s * cp, c * cp, -sp)
    }
    pub fn eye(&self) -> Vec3 {
        self.target - self.forward() * self.distance
    }
    pub fn view(&self) -> Mat4 {
        let f = self.forward();
        let up = vec3(-self.yaw.sin(), self.yaw.cos(), 0.0) * self.pitch.sin() + Vec3::Z * self.pitch.cos();
        glam::camera::rh::view::look_to_mat4(self.eye(), f, up)
    }
    /// Reversed depth without a far limit.
    pub fn projection(aspect: f32) -> Mat4 {
        glam::camera::rh::proj::directx::perspective_infinite_reverse(fov(), aspect, 0.8)
    }
    pub fn matrix(&self, aspect: f32) -> Mat4 {
        Self::projection(aspect) * self.view()
    }
    /// Direction from the eye through a point of the screen, 0 to 1 from the top left.
    pub fn ray(&self, at: Vec2, aspect: f32) -> Vec3 {
        let inv = self.matrix(aspect).inverse();
        let q = inv * Vec4::new(at.x * 2.0 - 1.0, 1.0 - at.y * 2.0, 0.5, 1.0);
        (q.truncate() / q.w - self.eye()).normalize()
    }
    /// Where a point falls on the screen, 0 to 1 from the top left; None behind the camera.
    pub fn project(&self, p: Vec3, aspect: f32) -> Option<Vec2> {
        let q = self.matrix(aspect) * p.extend(1.0);
        (q.w > 0.5).then(|| vec2(q.x / q.w * 0.5 + 0.5, 0.5 - q.y / q.w * 0.5))
    }
}

/// Everything the light depends on.
#[derive(Clone, Copy, Debug)]
pub struct Light {
    pub dir: Vec3,
    pub strength: f32,
    pub sun: Vec3,
    /// 0 by day, 1 at night.
    pub night: f32,
    pub zenith: Vec3,
    pub horizon: Vec3,
    pub bounce: Vec3,
    pub fog: f32,
    pub cloud: f32,
}

fn keys(h: f32, k: &[(f32, Vec3)]) -> Vec3 {
    let mut a = k[0];
    for b in k {
        if h <= b.0 {
            let t = if b.0 > a.0 { (h - a.0) / (b.0 - a.0) } else { 0.0 };
            return a.1.lerp(b.1, t);
        }
        a = *b;
    }
    a.1
}

pub fn light(hour: f32, cloudy: f32, rain: f32, fog: f32) -> Light {
    let h = hour.rem_euclid(24.0);
    let n = vec3(0.012, 0.022, 0.06);
    let zenith = keys(h, &[(0.0, n), (4.8, n), (6.0, vec3(0.16, 0.24, 0.48)), (8.0, vec3(0.17, 0.36, 0.78)), (16.5, vec3(0.17, 0.36, 0.78)), (18.2, vec3(0.15, 0.2, 0.44)), (19.4, n), (24.0, n)]);
    let nh = vec3(0.035, 0.05, 0.10);
    let horizon = keys(h, &[(0.0, nh), (4.8, nh), (5.9, vec3(0.75, 0.42, 0.30)), (7.5, vec3(0.62, 0.68, 0.76)), (12.0, vec3(0.58, 0.70, 0.86)), (16.5, vec3(0.66, 0.68, 0.72)), (18.1, vec3(0.85, 0.42, 0.22)), (19.4, nh), (24.0, nh)]);
    let sun_col = keys(h, &[(5.4, vec3(1.0, 0.42, 0.18)), (6.6, vec3(1.0, 0.68, 0.42)), (8.5, vec3(1.0, 0.92, 0.80)), (15.5, vec3(1.0, 0.93, 0.82)), (17.4, vec3(1.0, 0.70, 0.42)), (18.6, vec3(1.0, 0.36, 0.14))]);
    // Up in the east at six, through the northern sky, down in the west at six.
    let a = (h - 6.0) / 12.0 * std::f32::consts::PI;
    let day = a.sin();
    let sun_dir = vec3(a.cos(), 0.42, day.max(0.0) * 1.15 + 0.03).normalize();
    let moon_dir = vec3(-0.45, 0.35, 0.82).normalize();
    let up = ((day + 0.02) / 0.12).clamp(0.0, 1.0);
    let night = 1.0 - ((day + 0.10) / 0.30).clamp(0.0, 1.0);
    let is_day = day > -0.02;
    let cloud = (cloudy * 0.6 + rain * 0.95 + fog * 0.6).min(1.0);
    let mut l = Light {
        dir: if is_day { sun_dir } else { moon_dir },
        strength: if is_day { 3.1 * up * (1.0 - cloud * 0.8) } else { 0.32 * ((-day - 0.02) / 0.1).clamp(0.0, 1.0) * (1.0 - cloud * 0.6) },
        sun: if is_day { sun_col } else { vec3(0.55, 0.68, 1.0) },
        night,
        zenith,
        horizon,
        bounce: Vec3::ZERO,
        fog: 0.000_055 + rain * 0.000_35 + fog * 0.0032,
        cloud,
    };
    let grey = vec3(0.42, 0.45, 0.49) * (1.0 - night * 0.93);
    l.zenith = l.zenith.lerp(grey * 0.75, cloud * 0.85);
    l.horizon = l.horizon.lerp(grey, cloud * 0.85);
    // Nights stay readable.
    l.zenith += vec3(0.03, 0.042, 0.075) * night;
    l.bounce = (l.horizon * 0.35 + l.sun * l.strength * l.dir.z.max(0.0) * 0.10) * vec3(1.0, 0.86, 0.7);
    l
}
/// Cloud, rain and fog.
pub fn weather(w: Weather) -> Vec3 {
    match w {
        Weather::Clear => Vec3::ZERO,
        Weather::Overcast => Vec3::X,
        Weather::Rain => Vec3::Y,
        Weather::Fog => Vec3::Z,
    }
}
