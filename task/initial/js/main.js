// main.js — Gearworks bootstrap (INITIAL workspace: baseline shell only).
// Baseline: title screen, Enter starts level 1, arrow/WASD movement, HUD sync, stepTicks contract,
// PlayCanvas rendering. Settings/undo/redo/hints/progress persistence/level select/cleared flow are
// target features (see TASK.md R6-R10).
import { createSim, parseLevels, VERSION } from './sim.js';
import { LEVELS } from './levels.js';
import { createRenderer } from './render.js';

const params = new URLSearchParams(location.search);
const $ = (id) => document.getElementById(id);
const canvas = $('game');

const levels = parseLevels(LEVELS);
const sim = createSim({ levels });
const renderer = createRenderer(canvas);

const MOVE = {
  ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down',
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
};
let manualClock = params.get('manual') === '1';
let tickAcc = 0;

function act(ev) {
  paintNow();
}

window.addEventListener('keydown', (e) => {
  const code = e.code;
  const dir = MOVE[code];
  if (sim.state === 'playing' && dir) {
    e.preventDefault();
    if (!e.repeat) { sim.move(dir); paintNow(); }
    return;
  }
  if (e.repeat) return;
  if (sim.state === 'title') {
    if (code === 'Enter') { e.preventDefault(); sim.startLevel(1); paintNow(); return; }
    if (code === 'KeyL') { e.preventDefault(); sim.openLevels(); paintNow(); return; }
  } else if (sim.state === 'levels') {
    if (code === 'Escape' || code === 'KeyL') { e.preventDefault(); sim.toTitle(); paintNow(); return; }
  }
});

$('btn-start').addEventListener('click', () => { sim.startLevel(1); paintNow(); });
$('btn-levels').addEventListener('click', () => { sim.openLevels(); paintNow(); });
$('btn-close-levels').addEventListener('click', () => { sim.toTitle(); paintNow(); });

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
  resetProgress: () => { sim.toTitle(); paintNow(); return sim.state; },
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
