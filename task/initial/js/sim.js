// sim.js — Gearworks: pure deterministic grid-puzzle simulation (INITIAL workspace, baseline shell only).
// Implemented here: level loading, bounds/wall blocking, movement + move counter, state machine
// (title / playing / levels), snapshot shape. Target mechanics are NOT implemented — see TASK.md:
// crate pushing (R2), plates & gates (R3), conveyor (R4), portals (R5), cogs & exit (R6),
// stars & progress persistence (R7), undo/redo/reset/hints (R8), level flow & overlays (R9).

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

  function hasCrate(crates, c, r) { for (const p of crates) if (p[0] === c && p[1] === r) return true; return false; }

  // INITIAL movement: bounds, walls, crates (as plain obstacles) and ALL gates (always closed).
  // No pushing, no plates, no conveyor, no portals, no cogs, no exit handling (see TASK.md).
  function move(d) {
    const dir = DIRS[d];
    if (!dir || sim.state !== 'playing') return 'blocked';
    const lv = L();
    const tc = sim.player[0] + dir[0], tr = sim.player[1] + dir[1];
    let blocked = false;
    if (tc < 0 || tc >= lv.cols || tr < 0 || tr >= lv.rowsN) blocked = true;
    else if (lv.walls.has(key(tc, tr))) blocked = true;
    else if (lv.gates.has(key(tc, tr))) blocked = true;      // gates never open in the initial shell
    else if (hasCrate(sim.crates, tc, tr)) blocked = true;   // crates cannot be pushed yet
    if (blocked) {
      sim.statusText = 'BLOCKED';
      sim.lastEvent = 'blocked';
      return 'blocked';
    }
    sim.player = [tc, tr];
    sim.moves += 1;
    sim.statusText = 'MOVED';
    sim.lastEvent = 'move';
    return 'move';
  }

  function undo() { return null; }        // TODO R8
  function redo() { return null; }        // TODO R8
  function resetLevel() { return null; }  // TODO R8
  function hint() { return null; }        // TODO R8
  function nextAfterClear() { return null; } // TODO R9
  function onProgress() { /* TODO R7 */ }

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
    return sim.state;
  }

  function openLevels() {
    sim.state = 'levels';
    sim.levelIdx = -1;
    sim.statusText = 'READY';
    sim.lastEvent = 'level_select';
    return sim.state;
  }

  function addTicks(n) {
    sim.tick += Math.max(0, Math.floor(n));
    return sim.tick;
  }

  function setProgress(p) { sim.progress = defaultProgress(levels.length); }

  function snapshot() {
    const active = (sim.state === 'playing' || sim.state === 'cleared') && sim.levelIdx >= 0;
    const lv = active ? levels[sim.levelIdx] : null;
    const gatesOpen = [true, true, true];
    // initial shell: gates with a color that exists in the level are reported closed
    if (lv) {
      for (let col = 0; col < NCOLORS; col++) {
        let any = false;
        for (const g of lv.gates.values()) if (g === col) any = true;
        if (any) gatesOpen[col] = false;
      }
    }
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
      cogGot: 0,
      gatesOpen,
      moves: active ? sim.moves : 0,
      par: lv ? lv.par : 0,
      stars: 0,
      starsBest: 0,
      undoCount: 0,
      redoCount: 0,
      hintsLeft: active ? 3 : 0,
      hintText: '',
      statusText: sim.statusText,
      lastEvent: sim.lastEvent,
      cleared: false,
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
  return sim;
}
