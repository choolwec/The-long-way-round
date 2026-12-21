//! British English formatting (C7).
use crate::types::{Clock, Money};

fn group(n: u64) -> String {
    let s = n.to_string();
    let mut o = String::new();
    for (i, c) in s.chars().enumerate() {
        if i > 0 && (s.len() - i) % 3 == 0 {
            o.push(',');
        }
        o.push(c);
    }
    o
}
pub fn number(n: i64) -> String {
    format!("{}{}", if n < 0 { "-" } else { "" }, group(n.unsigned_abs()))
}
pub fn money(m: Money) -> String {
    let n = m.0.unsigned_abs();
    format!("{}ZMW {}.{:02}", if m.0 < 0 { "-" } else { "" }, group(n / 100), n % 100)
}
pub fn date(c: Clock) -> String {
    let (y, m, d) = c.ymd();
    format!("{d:02}/{m:02}/{y}")
}
pub fn time(c: Clock) -> String {
    let m = (c.hour() * 60.0) as u32;
    format!("{:02}:{:02}", m / 60 % 24, m % 60)
}
pub fn hour(h: f32) -> String {
    let m = (h.rem_euclid(24.0) * 60.0).round() as u32;
    format!("{:02}:{:02}", m / 60 % 24, m % 60)
}
pub fn distance(m: f32) -> String {
    if m < 1000.0 { format!("{:.0} m", m) } else { format!("{:.1} km", m / 1000.0) }
}
pub fn speed(ms: f32) -> String {
    format!("{:.0} km/h", ms * 3.6)
}
pub fn duration(s: f32) -> String {
    let s = s.max(0.0).round() as u32;
    if s < 60 { format!("{s} s") } else { format!("{} min {:02} s", s / 60, s % 60) }
}
pub fn plural(n: usize, one: &str, many: &str) -> String {
    format!("{} {}", number(n as i64), if n == 1 { one } else { many })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn house_formats() {
        assert_eq!(money(Money::zmw(1_250_000)), "ZMW 1,250,000.00");
        assert_eq!(money(Money(-150)), "-ZMW 1.50");
        assert_eq!(number(-1234567), "-1,234,567");
        assert_eq!(date(Clock::at(2027, 3, 7.5)), "01/03/2027");
        assert_eq!(time(Clock::at(2027, 3, 7.5)), "07:30");
        assert_eq!(speed(13.888), "50 km/h");
        assert_eq!(duration(187.0), "3 min 07 s");
        assert_eq!(distance(1530.0), "1.5 km");
    }
}
