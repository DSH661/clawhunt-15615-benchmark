// sim.js — Gearworks: pure deterministic grid-puzzle simulation (no DOM, no timers, no randomness).
// Reference implementation. Rules are documented in task/TASK.md + task/docs/rules.md.

export const VERSION = '1.0';
export const PROGRESS_KEY = 'gw.progress.v1';
export const NCOLORS = 3;

const DIRS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
const CONV = { '>': [1, 0], '<': [-1, 0], '^': [0, -1], 'v': [0, 1] };
const PLATE_CHARS = { '1': 0, '2': 1, '3': 2 };
const GATE_CHARS = { 'A': 0, 'B': 1, 'C': 2 };

export function defaultProgress(n) {
  return Array.from({ length: n }, () => ({ cleared: false, bestMoves: 0, stars: 0 }));
}

function key(c, r) { return c + ',' + r; }
function pair(k) { const p = k.split(','); return [Number(p[0]), Number(p[1])]; }
function cmpPair(a, b) { return a[0] - b[0] || a[1] - b[1]; }

function parseLevel(raw) {
  const rows = raw.rows.slice();
  const cols = Math.max(...rows.map((r) => r.length));
  const lv = {
    id: raw.id, name: raw.name, par: raw.par, hints: raw.hints.slice(), rows, cols, rowsN: rows.length,
    walls: new Set(), plates: [], platesByColor: [[], [], []], gates: new Map(),
    conveyors: new Map(), portals: {}, portalCells: new Map(), cogs: [], crates0: [], start: null, exit: null,
  };
  for (let r = 0; r < rows.length; r++) {
    if (rows[r].length !== cols) throw new Error(`level ${raw.id}: row ${r} length ${rows[r].length} != ${cols}`);
    for (let c = 0; c < cols; c++) {
      const ch = rows[r][c];
      const k = key(c, r);
      if (ch === '#') lv.walls.add(k);
      else if (ch === '@') lv.start = [c, r];
      else if (ch === 'G') lv.crates0.push([c, r]);
      else if (ch === '*') lv.cogs.push([c, r]);
      else if (ch === 'E') lv.exit = [c, r];
      else if (CONV[ch]) lv.conveyors.set(k, CONV[ch]);
      else if (ch in PLATE_CHARS) { const col = PLATE_CHARS[ch]; lv.plates.push({ col: c, row: r, color: col }); lv.platesByColor[col].push([c, r]); }
      else if (ch in GATE_CHARS) lv.gates.set(k, GATE_CHARS[ch]);
      else if (ch === 'a' || ch === 'b') { lv.portals[ch] = [c, r]; lv.portalCells.set(k, ch); }
      else if (ch !== '.') throw new Error(`level ${raw.id}: bad char ${ch}`);
    }
  }
  lv.crates0.sort(cmpPair);
  lv.cogs.sort(cmpPair);
  return lv;
}

export function parseLevels(rawLevels) {
  return rawLevels.map(parseLevel);
}

export function createSim(opts = {}) {
  const levels = opts.levels;
  const hooks = opts.hooks || {};
  const sim = {
    version: VERSION,
    state: 'title',
    tick: 0,
    levelIdx: -1,
    moves: 0,
    player: null,
    crates: [],
    cogsRemaining: [],
    history: [],
    redoStack: [],
    hintsLeft: 0,
    hintText: '',
    statusText: 'READY',
    lastEvent: 'title',
    cleared: false,
    stars: 0,
    progress: defaultProgress(levels.length),
  };

  function sanitizeProgress(src) {
    const out = defaultProgress(levels.length);
    if (!Array.isArray(src)) return out;
    for (let i = 0; i < levels.length; i++) {
      const s = src[i];
      if (!s || typeof s !== 'object') continue;
      const cleared = !!s.cleared;
      const stars = Math.max(0, Math.min(3, Math.floor(Number(s.stars) || 0)));
      const bm = Math.floor(Number(s.bestMoves) || 0);
      out[i] = { cleared, bestMoves: cleared ? Math.max(0, bm) : 0, stars: cleared ? stars : 0 };
    }
    return out;
  }
  sim.progress = sanitizeProgress(opts.progress);

  function L() { return levels[sim.levelIdx]; }

  function freshLevel(idx) {
    const lv = levels[idx];
    sim.levelIdx = idx;
    sim.state = 'playing';
    sim.moves = 0;
    sim.player = lv.start.slice();
    sim.crates = lv.crates0.map((p) => p.slice());
    sim.cogsRemaining = lv.cogs.map((p) => p.slice());
    sim.history = [];
    sim.redoStack = [];
    sim.hintsLeft = 3;
    sim.hintText = '';
    sim.statusText = 'READY';
    sim.lastEvent = 'start';
    sim.cleared = false;
    sim.stars = 0;
  }

  function gatesOpenFor(crates) {
    const has = new Set(crates.map((p) => key(p[0], p[1])));
    const out = [];
    for (let col = 0; col < NCOLORS; col++) {
      const pls = L().platesByColor[col];
      if (pls.length) out.push(pls.every((p) => has.has(key(p[0], p[1]))));
      else {
        let anyGate = false;
        for (const g of L().gates.values()) if (g === col) anyGate = true;
        out.push(!anyGate);
      }
    }
    return out;
  }
  function gateClosedAt(c, r, crates) {
    const lv = L();
    const k = key(c, r);
    if (!lv.gates.has(k)) return false;
    return !gatesOpenFor(crates)[lv.gates.get(k)];
  }
  function inBounds(lv, c, r) { return c >= 0 && c < lv.cols && r >= 0 && r < lv.rowsN; }
  function hasCrate(crates, c, r) { for (const p of crates) if (p[0] === c && p[1] === r) return true; return false; }

  function snap() {
    return { player: sim.player.slice(), crates: sim.crates.map((p) => p.slice()), cogs: sim.cogsRemaining.map((p) => p.slice()), moves: sim.moves };
  }
  function restore(s) {
    sim.player = s.player.slice();
    sim.crates = s.crates.map((p) => p.slice());
    sim.cogsRemaining = s.cogs.map((p) => p.slice());
    sim.moves = s.moves;
  }

  function fail() {
    sim.statusText = 'BLOCKED';
    sim.lastEvent = 'blocked';
    return 'blocked';
  }

  function move(d) {
    const dir = DIRS[d];
    if (!dir) return 'blocked';
    if (sim.state !== 'playing' || sim.cleared) return 'blocked';
    const lv = L();
    const pc = sim.player[0], pr = sim.player[1];
    const tc = pc + dir[0], tr = pr + dir[1];
    if (!inBounds(lv, tc, tr) || lv.walls.has(key(tc, tr))) return fail();
    if (gateClosedAt(tc, tr, sim.crates)) return fail();
    let event = 'move';
    let crates = sim.crates;
    if (hasCrate(crates, tc, tr)) {
      const t2c = tc + dir[0], t2r = tr + dir[1];
      if (!inBounds(lv, t2c, t2r) || lv.walls.has(key(t2c, t2r))) return fail();
      if (hasCrate(crates, t2c, t2r)) return fail();
      if (gateClosedAt(t2c, t2r, crates)) return fail();
      if (t2c === lv.exit[0] && t2r === lv.exit[1]) return fail();
      if (lv.portalCells.has(key(t2c, t2r))) return fail();
      if (lv.gates.has(key(t2c, t2r))) return fail();
      crates = crates.map((p) => p.slice());
      for (const p of crates) if (p[0] === tc && p[1] === tr) { p[0] = t2c; p[1] = t2r; break; }
      crates.sort(cmpPair);
      event = 'push';
    }
    let c = tc, r = tr;
    if (gateClosedAt(c, r, crates)) return fail();
    const remaining = sim.cogsRemaining.map((p) => p.slice());
    const collect = (cc, rr) => {
      for (let i = 0; i < remaining.length; i++) {
        if (remaining[i][0] === cc && remaining[i][1] === rr) { remaining.splice(i, 1); break; }
      }
    };
    collect(c, r);
    const conv = lv.conveyors.get(key(c, r));
    if (conv) {
      const c3 = c + conv[0], r3 = r + conv[1];
      if (inBounds(lv, c3, r3) && !lv.walls.has(key(c3, r3)) && !hasCrate(crates, c3, r3) && !gateClosedAt(c3, r3, crates)) {
        c = c3; r = r3;
        collect(c, r);
      }
    }
    const pch = lv.portalCells.get(key(c, r));
    if (pch) {
      const other = pch === 'a' ? lv.portals.b : lv.portals.a;
      c = other[0]; r = other[1];
      collect(c, r);
    }
    if (gateClosedAt(c, r, crates)) return fail();
    // commit
    sim.history.push(snap());
    sim.redoStack = [];
    sim.player = [c, r];
    sim.crates = crates;
    sim.cogsRemaining = remaining.slice().sort(cmpPair);
    sim.moves += 1;
    if (c === lv.exit[0] && r === lv.exit[1] && remaining.length === 0) {
      sim.cleared = true;
      sim.state = 'cleared';
      sim.stars = sim.moves <= lv.par ? 3 : sim.moves <= lv.par + 4 ? 2 : 1;
      const old = sim.progress[sim.levelIdx];
      const best = old.cleared && old.bestMoves > 0 ? Math.min(old.bestMoves, sim.moves) : sim.moves;
      sim.progress[sim.levelIdx] = { cleared: true, bestMoves: best, stars: Math.max(old.stars, sim.stars) };
      sim.statusText = 'CLEARED';
      sim.lastEvent = 'cleared';
      if (typeof hooks.onProgress === 'function') hooks.onProgress(sim.progress.map((p) => ({ ...p })));
      return 'cleared';
    }
    if (c === lv.exit[0] && r === lv.exit[1]) {
      sim.statusText = 'NEED COGS';
      sim.lastEvent = 'need_cogs';
      return 'need_cogs';
    }
    sim.statusText = event === 'push' ? 'PUSHED' : 'MOVED';
    sim.lastEvent = event;
    return event;
  }

  function undo() {
    if (sim.state !== 'playing' || sim.cleared || sim.history.length === 0) return null;
    const cur = snap();
    const prev = sim.history.pop();
    sim.redoStack.push(cur);
    restore(prev);
    sim.statusText = 'UNDONE';
    sim.lastEvent = 'undo';
    return 'undo';
  }

  function redo() {
    if (sim.state !== 'playing' || sim.cleared || sim.redoStack.length === 0) return null;
    const cur = snap();
    const nxt = sim.redoStack.pop();
    sim.history.push(cur);
    restore(nxt);
    sim.statusText = 'REDONE';
    sim.lastEvent = 'redo';
    return 'redo';
  }

  function resetLevel() {
    if (sim.levelIdx < 0 || (sim.state !== 'playing' && sim.state !== 'cleared')) return null;
    freshLevel(sim.levelIdx);
    sim.statusText = 'READY';
    sim.lastEvent = 'reset';
    return 'reset';
  }

  function hint() {
    if (sim.state !== 'playing' || sim.cleared) return null;
    if (sim.hintsLeft <= 0) {
      sim.statusText = 'NO HINTS LEFT';
      sim.lastEvent = 'hint_empty';
      return 'hint_empty';
    }
    sim.hintsLeft -= 1;
    sim.hintText = L().hints[2 - sim.hintsLeft];
    sim.statusText = 'HINT: ' + sim.hintText;
    sim.lastEvent = 'hint';
    return 'hint';
  }

  function startLevel(n) {
    const idx = Math.floor(Number(n)) - 1;
    if (!(idx >= 0 && idx < levels.length)) return null;
    freshLevel(idx);
    return sim.state;
  }

  function toTitle() {
    sim.state = 'title';
    sim.levelIdx = -1;
    sim.statusText = 'READY';
    sim.lastEvent = 'title';
    sim.cleared = false;
    return sim.state;
  }

  function openLevels() {
    sim.state = 'levels';
    sim.levelIdx = -1;
    sim.statusText = 'READY';
    sim.lastEvent = 'level_select';
    sim.cleared = false;
    return sim.state;
  }

  function nextAfterClear() {
    if (sim.state !== 'cleared') return null;
    if (sim.levelIdx < levels.length - 1) return startLevel(sim.levelIdx + 2);
    return toTitle();
  }

  function addTicks(n) {
    const k = Math.max(0, Math.floor(n));
    sim.tick += k;
    return sim.tick;
  }

  function setProgress(p) {
    sim.progress = sanitizeProgress(p);
  }

  function setPausedNoop() {}

  function snapshot() {
    const active = (sim.state === 'playing' || sim.state === 'cleared') && sim.levelIdx >= 0;
    const lv = active ? levels[sim.levelIdx] : null;
    const gatesOpen = active ? gatesOpenFor(sim.crates) : [true, true, true];
    const cogTotal = lv ? lv.cogs.length : 0;
    const prog = sim.progress.map((p) => ({ cleared: !!p.cleared, bestMoves: p.bestMoves, stars: p.stars }));
    let clearedCount = 0, totalStars = 0;
    for (const p of prog) { if (p.cleared) clearedCount += 1; totalStars += p.stars; }
    return {
      version: VERSION,
      state: sim.state,
      tick: sim.tick,
      level: active ? sim.levelIdx + 1 : 0,
      levelName: lv ? lv.name : '',
      cols: lv ? lv.cols : 0,
      rows: lv ? lv.rowsN : 0,
      grid: lv ? lv.rows.slice() : [],
      player: active ? { col: sim.player[0], row: sim.player[1] } : null,
      crates: active ? sim.crates.map((p) => p.slice()) : [],
      cogsRemaining: active ? sim.cogsRemaining.map((p) => p.slice()) : [],
      cogTotal,
      cogGot: active ? cogTotal - sim.cogsRemaining.length : 0,
      gatesOpen,
      moves: active ? sim.moves : 0,
      par: lv ? lv.par : 0,
      stars: active ? sim.stars : 0,
      starsBest: active ? sim.progress[sim.levelIdx].stars : 0,
      undoCount: active ? sim.history.length : 0,
      redoCount: active ? sim.redoStack.length : 0,
      hintsLeft: active ? sim.hintsLeft : 0,
      hintText: active ? sim.hintText : '',
      statusText: sim.statusText,
      lastEvent: sim.lastEvent,
      cleared: active ? sim.cleared : false,
      clearedCount,
      totalStars,
      progress: prog,
    };
  }

  sim.move = move;
  sim.undo = undo;
  sim.redo = redo;
  sim.resetLevel = resetLevel;
  sim.hint = hint;
  sim.startLevel = startLevel;
  sim.toTitle = toTitle;
  sim.openLevels = openLevels;
  sim.nextAfterClear = nextAfterClear;
  sim.addTicks = addTicks;
  sim.setProgress = setProgress;
  sim.snapshot = snapshot;
  sim.setPausedNoop = setPausedNoop;
  return sim;
}
