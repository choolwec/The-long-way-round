//! Slot map with generations. Iteration is always in slot order, so it is deterministic.
use serde::{Deserialize, Serialize};
use std::marker::PhantomData;

pub trait Key: Copy + Eq {
    fn new(slot: u32, generation: u32) -> Self;
    fn slot(self) -> usize;
    fn generation(self) -> u32;
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct Entry<V> {
    generation: u32,
    value: Option<V>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Slab<K, V> {
    entries: Vec<Entry<V>>,
    free: Vec<u32>,
    len: usize,
    /// Slots kept empty because something removed from them may be put back.
    #[serde(skip)]
    held: std::collections::HashSet<u32>,
    #[serde(skip)]
    _k: PhantomData<fn() -> K>,
}

impl<K, V> Default for Slab<K, V> {
    fn default() -> Self {
        Self { entries: Vec::new(), free: Vec::new(), len: 0, held: Default::default(), _k: PhantomData }
    }
}

impl<K: Key, V> Slab<K, V> {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn len(&self) -> usize {
        self.len
    }
    pub fn is_empty(&self) -> bool {
        self.len == 0
    }
    /// Number of slots, for tables indexed by `slot()`.
    pub fn capacity(&self) -> usize {
        self.entries.len()
    }
    pub fn insert(&mut self, v: V) -> K {
        self.len += 1;
        let at = if self.held.is_empty() { self.free.len().checked_sub(1) } else { self.free.iter().rposition(|s| !self.held.contains(s)) };
        if let Some(s) = at.map(|i| self.free.remove(i)) {
            let e = &mut self.entries[s as usize];
            e.value = Some(v);
            K::new(s, e.generation)
        } else {
            self.entries.push(Entry { generation: 1, value: Some(v) });
            K::new(self.entries.len() as u32 - 1, 1)
        }
    }
    /// Says which empty slots must not be given to anything new.
    pub fn hold(&mut self, slots: impl Iterator<Item = K>) {
        self.held = slots.map(|k| k.slot() as u32).collect();
    }
    pub fn remove(&mut self, k: K) -> Option<V> {
        let e = self.entries.get_mut(k.slot())?;
        if e.generation != k.generation() {
            return None;
        }
        let v = e.value.take()?;
        e.generation += 1;
        self.free.push(k.slot() as u32);
        self.len -= 1;
        Some(v)
    }
    /// Puts a removed value back under its old key (undo). Returns false if the slot is in use.
    pub fn restore(&mut self, k: K, v: V) -> bool {
        while self.entries.len() <= k.slot() {
            let s = self.entries.len() as u32;
            self.entries.push(Entry { generation: 1, value: None });
            self.free.push(s);
        }
        let e = &mut self.entries[k.slot()];
        if e.value.is_some() {
            return false;
        }
        e.generation = k.generation();
        e.value = Some(v);
        self.free.retain(|&f| f as usize != k.slot());
        self.len += 1;
        true
    }
    pub fn get(&self, k: K) -> Option<&V> {
        self.entries.get(k.slot()).filter(|e| e.generation == k.generation())?.value.as_ref()
    }
    pub fn get_mut(&mut self, k: K) -> Option<&mut V> {
        self.entries.get_mut(k.slot()).filter(|e| e.generation == k.generation())?.value.as_mut()
    }
    pub fn contains(&self, k: K) -> bool {
        self.get(k).is_some()
    }
    pub fn iter(&self) -> impl Iterator<Item = (K, &V)> {
        self.entries.iter().enumerate().filter_map(|(i, e)| e.value.as_ref().map(|v| (K::new(i as u32, e.generation), v)))
    }
    pub fn iter_mut(&mut self) -> impl Iterator<Item = (K, &mut V)> {
        self.entries.iter_mut().enumerate().filter_map(|(i, e)| {
            let g = e.generation;
            e.value.as_mut().map(|v| (K::new(i as u32, g), v))
        })
    }
    pub fn keys(&self) -> impl Iterator<Item = K> + '_ {
        self.iter().map(|(k, _)| k)
    }
    pub fn values(&self) -> impl Iterator<Item = &V> {
        self.entries.iter().filter_map(|e| e.value.as_ref())
    }
    pub fn values_mut(&mut self) -> impl Iterator<Item = &mut V> {
        self.entries.iter_mut().filter_map(|e| e.value.as_mut())
    }
    /// The live key in a slot, if any.
    pub fn key_at(&self, slot: usize) -> Option<K> {
        self.entries.get(slot).filter(|e| e.value.is_some()).map(|e| K::new(slot as u32, e.generation))
    }
    pub fn clear(&mut self) {
        for k in self.keys().collect::<Vec<_>>() {
            self.remove(k);
        }
    }
}

impl<K: Key, V> std::ops::Index<K> for Slab<K, V> {
    type Output = V;
    fn index(&self, k: K) -> &V {
        self.get(k).expect("stale key")
    }
}
impl<K: Key, V> std::ops::IndexMut<K> for Slab<K, V> {
    fn index_mut(&mut self, k: K) -> &mut V {
        self.get_mut(k).expect("stale key")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::NodeId;
    #[test]
    fn stale_keys_do_not_resolve() {
        let mut s: Slab<NodeId, i32> = Slab::new();
        let a = s.insert(1);
        assert_eq!(s.remove(a), Some(1));
        let b = s.insert(2);
        assert_eq!(a.slot(), b.slot());
        assert!(s.get(a).is_none());
        assert_eq!(s[b], 2);
        assert_eq!(s.len(), 1);
    }
    #[test]
    fn restore_brings_back_the_same_key() {
        let mut s: Slab<NodeId, i32> = Slab::new();
        let a = s.insert(1);
        let _b = s.insert(5);
        s.remove(a);
        assert!(s.restore(a, 7));
        assert_eq!(s[a], 7);
        assert!(!s.restore(a, 8));
        let c = s.insert(9);
        assert_ne!(c.slot(), a.slot());
    }
}
