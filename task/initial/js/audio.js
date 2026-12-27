// audio.js — tiny procedural WebAudio synth for Gearworks (off by default, M toggles, never throws).
const TONES = {
  step: [440, 0.04, 'triangle'],
  push: [300, 0.07, 'square'],
  bump: [150, 0.09, 'sawtooth'],
  win: [880, 0.22, 'triangle'],
  tick: [620, 0.05, 'sine'],
  hint: [760, 0.12, 'sine'],
};

export function createAudio(opts = {}) {
  let enabled = !opts.muted;
  let ctx = null;
  function ensure() {
    if (ctx) return ctx;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    } catch (e) { ctx = null; }
    return ctx;
  }
  return {
    toggle() {
      enabled = !enabled;
      if (enabled) { const c = ensure(); if (c && c.state === 'suspended') { try { c.resume(); } catch (e) { /* ignore */ } } }
      return enabled;
    },
    isEnabled() { return enabled; },
    play(kind) {
      if (!enabled) return;
      const c = ensure();
      if (!c) return;
      const spec = TONES[kind] || TONES.step;
      try {
        const [freq, dur, type] = spec;
        const osc = c.createOscillator();
        const gain = c.createGain();
        osc.type = type; osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.0001, c.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.06, c.currentTime + 0.01);
        gain.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + dur);
        osc.connect(gain); gain.connect(c.destination);
        osc.start(); osc.stop(c.currentTime + dur + 0.02);
      } catch (e) { /* audio must never break the game */ }
    },
  };
}
