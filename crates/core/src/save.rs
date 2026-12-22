//! Save container (C5): magic, version, checksum, compressed payload.
use serde::{Serialize, de::DeserializeOwned};

pub const MAGIC: &[u8; 4] = b"LWR1";
/// Raise when any saved structure changes shape.
pub const VERSION: u32 = 2;
/// The oldest format that can still be opened.
pub const OLDEST: u32 = 1;

#[derive(Debug, PartialEq, Eq)]
pub enum SaveError {
    NotASave,
    WrongVersion(u32),
    Damaged,
    Io(String),
}
impl std::fmt::Display for SaveError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::NotASave => write!(f, "This file is not a saved game."),
            Self::WrongVersion(v) => write!(f, "This game was saved by a different version (format {v}, this game reads {VERSION})."),
            Self::Damaged => write!(f, "This saved game is damaged and cannot be opened."),
            Self::Io(e) => write!(f, "The file could not be read or written: {e}"),
        }
    }
}
impl std::error::Error for SaveError {}

fn checksum(b: &[u8]) -> u64 {
    b.chunks(8).fold(0x1234_5678_9abc_def0, |h, c| {
        let mut w = [0u8; 8];
        w[..c.len()].copy_from_slice(c);
        crate::hash2(h, u64::from_le_bytes(w))
    })
}

pub fn encode<T: Serialize>(v: &T) -> Result<Vec<u8>, SaveError> {
    encode_with(v, &[])
}
/// The same, with more bytes behind the main record.
pub fn encode_with<T: Serialize>(v: &T, more: &[u8]) -> Result<Vec<u8>, SaveError> {
    let mut raw = postcard::to_stdvec(v).map_err(|e| SaveError::Io(e.to_string()))?;
    raw.extend_from_slice(more);
    let packed = lz4_flex::compress_prepend_size(&raw);
    let mut out = Vec::with_capacity(packed.len() + 16);
    out.extend_from_slice(MAGIC);
    out.extend_from_slice(&VERSION.to_le_bytes());
    out.extend_from_slice(&checksum(&packed).to_le_bytes());
    out.extend_from_slice(&packed);
    Ok(out)
}

pub fn decode<T: DeserializeOwned>(b: &[u8]) -> Result<T, SaveError> {
    decode_with(b).map(|x| x.0)
}
pub fn decode_with<T: DeserializeOwned>(b: &[u8]) -> Result<(T, Vec<u8>), SaveError> {
    if b.len() < 16 || &b[..4] != MAGIC {
        return Err(SaveError::NotASave);
    }
    let v = u32::from_le_bytes(b[4..8].try_into().unwrap());
    if !(OLDEST..=VERSION).contains(&v) {
        return Err(SaveError::WrongVersion(v));
    }
    if u64::from_le_bytes(b[8..16].try_into().unwrap()) != checksum(&b[16..]) {
        return Err(SaveError::Damaged);
    }
    let raw = lz4_flex::decompress_size_prepended(&b[16..]).map_err(|_| SaveError::Damaged)?;
    postcard::take_from_bytes(&raw).map(|(v, rest)| (v, rest.to_vec())).map_err(|_| SaveError::Damaged)
}

/// Writes to a temporary file first, so a crash never leaves a half-written save.
pub fn write_file(path: &std::path::Path, bytes: &[u8]) -> Result<(), SaveError> {
    let io = |e: std::io::Error| SaveError::Io(e.to_string());
    if let Some(d) = path.parent() {
        std::fs::create_dir_all(d).map_err(io)?;
    }
    let tmp = path.with_extension("tmp");
    std::fs::write(&tmp, bytes).map_err(io)?;
    std::fs::rename(&tmp, path).map_err(io)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn round_trip_and_clear_errors() {
        let v: Vec<(u32, String)> = (0..100).map(|i| (i, format!("item {i}"))).collect();
        let b = encode(&v).unwrap();
        assert_eq!(decode::<Vec<(u32, String)>>(&b).unwrap(), v);
        assert_eq!(decode::<u8>(b"nonsense"), Err(SaveError::NotASave));
        let mut d = b.clone();
        *d.last_mut().unwrap() ^= 1;
        assert_eq!(decode::<Vec<(u32, String)>>(&d), Err(SaveError::Damaged));
        let mut d = b;
        d[4] = 99;
        assert_eq!(decode::<Vec<(u32, String)>>(&d), Err(SaveError::WrongVersion(99)));
    }
}
