//! Asks the graphics card how long each drawing pass takes. Only used for measuring.
use std::sync::Arc;
use std::sync::atomic::{AtomicU8, Ordering::SeqCst};
use wgpu::*;

const MOST: u32 = 16;
struct Slot {
    buf: Buffer,
    names: Vec<&'static str>,
    /// 0 free, 1 on its way, 2 ready to read, 3 failed.
    state: Arc<AtomicU8>,
}
pub struct Timer {
    set: QuerySet,
    raw: Buffer,
    slots: Vec<Slot>,
    names: Vec<&'static str>,
    period: f32,
    sent: Option<usize>,
}
impl Timer {
    /// None when the card cannot tell the time.
    pub fn new(d: &Device, q: &Queue) -> Option<Self> {
        d.features().contains(Features::TIMESTAMP_QUERY).then(|| {
            let size = MOST as u64 * 16;
            let slot = |_| Slot { buf: d.create_buffer(&BufferDescriptor { label: Some("times"), size, usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false }), names: vec![], state: Default::default() };
            Self {
                set: d.create_query_set(&QuerySetDescriptor { label: Some("times"), ty: QueryType::Timestamp, count: MOST * 2 }),
                raw: d.create_buffer(&BufferDescriptor { label: Some("times"), size, usage: BufferUsages::QUERY_RESOLVE | BufferUsages::COPY_SRC, mapped_at_creation: false }),
                slots: (0..6).map(slot).collect(),
                names: vec![],
                period: q.get_timestamp_period(),
                sent: None,
            }
        })
    }
    pub fn pass(&mut self, name: &'static str) -> Option<RenderPassTimestampWrites<'_>> {
        let i = self.names.len() as u32;
        (i < MOST).then(|| {
            self.names.push(name);
            RenderPassTimestampWrites { query_set: &self.set, beginning_of_pass_write_index: Some(i * 2), end_of_pass_write_index: Some(i * 2 + 1) }
        })
    }
    /// After the last pass of a frame.
    pub fn close(&mut self, e: &mut CommandEncoder) {
        let names = std::mem::take(&mut self.names);
        if names.is_empty() {
            return;
        }
        if let Some(i) = self.slots.iter().position(|s| s.state.load(SeqCst) == 0) {
            e.resolve_query_set(&self.set, 0..names.len() as u32 * 2, &self.raw, 0);
            e.copy_buffer_to_buffer(&self.raw, 0, &self.slots[i].buf, 0, names.len() as u64 * 16);
            self.slots[i].names = names;
            self.sent = Some(i);
        }
    }
    /// After the frame has been handed over.
    pub fn sent(&mut self, d: &Device) {
        if let Some(i) = self.sent.take() {
            let s = &self.slots[i];
            s.state.store(1, SeqCst);
            let flag = s.state.clone();
            s.buf.slice(..).map_async(MapMode::Read, move |r| flag.store(if r.is_ok() { 2 } else { 3 }, SeqCst));
        }
        let _ = d.poll(PollType::Poll);
    }
    /// Milliseconds by pass, from the frames that have come back.
    pub fn take(&mut self) -> Vec<(&'static str, f32)> {
        let mut out: Vec<(&'static str, f32)> = vec![];
        for s in &mut self.slots {
            match s.state.load(SeqCst) {
                2 => {
                    if let Ok(m) = s.buf.slice(..).get_mapped_range() {
                        let t: &[u64] = bytemuck::cast_slice(&m);
                        out.extend(s.names.iter().enumerate().map(|(i, n)| (*n, t[i * 2 + 1].saturating_sub(t[i * 2]) as f32 * self.period / 1e6)));
                    }
                    s.buf.unmap();
                    s.state.store(0, SeqCst);
                }
                3 => s.state.store(0, SeqCst),
                _ => {}
            }
        }
        out
    }
}
