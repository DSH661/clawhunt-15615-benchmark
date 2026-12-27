// main.js — Gearworks bootstrap: DOM sync, keyboard input, progress persistence, rAF loop, test contract.
import { createSim, parseLevels, VERSION, PROGRESS_KEY, defaultProgress } from './sim.js';
import { LEVELS } from './levels.js';
import { createRenderer } from './render.js';
import { createAudio } from './audio.js';

const params = new URLSearchParams(location.search);
const $ = (id) => document.getElementById(id);
const canvas = $('game');

function safeLoad(key) {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (e) { return null; }
}
function safeSave(key, obj) {
  try { localStorage.setItem(key, JSON.stringify(obj)); return true; } catch (e) { return false; }
}
function sanitizeProgress(raw) {
  const out = defaultProgress(LEVELS.length);
  const src = raw && typeof raw === 'object' && Array.isArray(raw.levels) ? raw.levels : (Array.isArray(raw) ? raw : []);
  for (let i = 0; i < LEVELS.length; i++) {
    const s = src[i];
    if (!s || typeof s !== 'object') continue;
    const cleared = !!s.cleared;
    const stars = Math.max(0, Math.min(3, Math.floor(Number(s.stars) || 0)));
    const bm = Math.max(0, Math.floor(Number(s.bestMoves) || 0));
    out[i] = cleared ? { cleared: true, bestMoves: bm, stars } : { cleared: false, bestMoves: 0, stars: 0 };
  }
  return out;
}

let progress = sanitizeProgress(safeLoad(PROGRESS_KEY));
const levels = parseLevels(LEVELS);
const sim = createSim({
  levels,
  progress,
  hooks: {
    onProgress(p) {
      progress = p;
      safeSave(PROGRESS_KEY, { version: 1, levels: p, updatedAt: new Date().toISOString() });
    },
  },
});
const renderer = createRenderer(canvas);
const audio = createAudio({ muted: params.get('mute') === '1' });

const MOVE = {
  ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down',
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
};
let manualClock = params.get('manual') === '1';
let tickAcc = 0;

// URL ?level=N starts directly in that level
const lvlParam = params.get('level');
if (lvlParam !== null && /^[1-9]$/.test(lvlParam)) {
  const n = parseInt(lvlParam, 10);
  if (n >= 1 && n <= levels.length) sim.startLevel(n);
}

function soundFor(ev) {
  if (ev === 'push' || ev === 'move') audio.play('step');
  else if (ev === 'blocked') audio.play('bump');
  else if (ev === 'cleared') audio.play('win');
  else if (ev === 'undo' || ev === 'redo' || ev === 'reset') audio.play('tick');
  else if (ev === 'hint' || ev === 'hint_empty') audio.play('hint');
}

function startNextUnfinished() {
  let idx = 0;
  for (let i = 0; i < levels.length; i++) { if (!sim.progress[i].cleared) { idx = i; break; } if (i === levels.length - 1) idx = 0; }
  sim.startLevel(idx + 1);
}

function act(ev) {
  if (ev) soundFor(ev);
  paintNow();
}

window.addEventListener('keydown', (e) => {
  const code = e.code;
  if (code === 'KeyM') { if (!e.repeat) audio.toggle(); return; }
  const dir = MOVE[code];
  const st = sim.state;
  if (st === 'playing') {
    if (dir) { e.preventDefault(); if (!e.repeat) act(sim.move(dir)); return; }
    if (e.repeat) return;
    if (code === 'KeyZ') { e.preventDefault(); act(sim.undo()); return; }
    if (code === 'KeyY') { e.preventDefault(); act(sim.redo()); return; }
    if (code === 'KeyR') { e.preventDefault(); act(sim.resetLevel()); return; }
    if (code === 'KeyH') { e.preventDefault(); act(sim.hint()); return; }
  } else if (st === 'title') {
    if (e.repeat) return;
    if (code === 'Enter') { e.preventDefault(); startNextUnfinished(); paintNow(); return; }
    if (code === 'KeyL') { e.preventDefault(); sim.openLevels(); paintNow(); return; }
  } else if (st === 'cleared') {
    if (e.repeat) return;
    if (code === 'Enter') { e.preventDefault(); act(sim.nextAfterClear()); return; }
    if (code === 'KeyR') { e.preventDefault(); act(sim.resetLevel()); return; }
    if (code === 'KeyL') { e.preventDefault(); act(sim.openLevels()); return; }
  } else if (st === 'levels') {
    if (e.repeat) return;
    if (code === 'Escape' || code === 'KeyL') { e.preventDefault(); act(sim.toTitle()); return; }
  }
});

function on(id, ev, fn) { const el = $(id); if (el) el.addEventListener(ev, fn); }
on('btn-start', 'click', () => { startNextUnfinished(); paintNow(); });
on('btn-levels', 'click', () => { sim.openLevels(); paintNow(); });
on('btn-next', 'click', () => { act(sim.nextAfterClear()); });
on('btn-replay', 'click', () => { act(sim.resetLevel()); });
on('btn-close-levels', 'click', () => { act(sim.toTitle()); });
for (let i = 1; i <= levels.length; i++) {
  on('lvl-btn-' + i, 'click', () => { act(sim.startLevel(i)); });
}

function setText(id, text) { const el = $(id); if (el && el.textContent !== text) el.textContent = text; }
function toggle(id, show) { const el = $(id); if (el) el.classList.toggle('hidden', !show); }

function syncDomFrom(s) {
  setText('hud-level', `LEVEL ${s.level}/${levels.length}`);
  setText('hud-moves', `MOVES ${s.moves}`);
  setText('hud-par', `PAR ${s.par}`);
  setText('hud-cogs', `COGS ${s.cogGot}/${s.cogTotal}`);
  setText('hud-hints', `HINTS ${s.hintsLeft}`);
  setText('hud-status', s.statusText);
  setText('level-name', s.levelName || 'Gearworks');
  setText('title-progress', `CLEARED ${s.clearedCount}/${levels.length} · STARS ${s.totalStars}`);
  toggle('screen-title', s.state === 'title');
  toggle('screen-cleared', s.state === 'cleared');
  toggle('screen-levels', s.state === 'levels');
  if (s.state === 'cleared') {
    setText('cleared-title', `LEVEL ${s.level} CLEARED`);
    setText('cleared-stats', `MOVES ${s.moves} · PAR ${s.par} · STARS ${s.stars}/3`);
    setText('btn-next', s.level < levels.length ? '下一关 (Enter)' : '完成 (Enter)');
  }
  for (let i = 1; i <= levels.length; i++) {
    setText('lvl-btn-' + i, `LEVEL ${i} · ${s.progress[i - 1].stars}/3`);
  }
}

function paintNow() {
  const s = sim.snapshot();
  renderer.sync(s);
  renderer.frame(0);
  syncDomFrom(s);
}

window.Gearworks = {
  version: VERSION,
  getState: () => sim.snapshot(),
  startLevel: (n) => { const r = sim.startLevel(n); paintNow(); return r; },
  toTitle: () => { sim.toTitle(); paintNow(); return sim.state; },
  openLevels: () => { sim.openLevels(); paintNow(); return sim.state; },
  closeLevels: () => { sim.toTitle(); paintNow(); return sim.state; },
  resetProgress: () => {
    progress = defaultProgress(levels.length);
    sim.setProgress(progress);
    try { localStorage.removeItem(PROGRESS_KEY); } catch (e) { /* ignore */ }
    sim.toTitle();
    paintNow();
    return sim.state;
  },
  stepTicks: (n = 1) => { manualClock = true; const t = sim.addTicks(n); return t; },
  resumeClock: () => { manualClock = false; tickAcc = 0; last = performance.now(); return true; },
  isManualClock: () => manualClock,
};

let last = performance.now();
function frame(now) {
  const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
  last = now;
  if (!manualClock) {
    tickAcc += dt * 60;
    const n = Math.floor(tickAcc);
    tickAcc -= n;
    if (n > 0) sim.addTicks(n);
  }
  const s = sim.snapshot();
  renderer.sync(s);
  renderer.frame(dt);
  syncDomFrom(s);
  requestAnimationFrame(frame);
}

paintNow();
requestAnimationFrame(frame);
