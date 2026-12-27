// ALT implementation (second correct implementation, structurally different):
// module-level pure reducer functions over flat immutable state objects + a thin controller.
// Same public contract and same specification numbers as solution/reference/js/sim.js.

export const VERSION = '1.0';
export const PROGRESS_KEY = 'gw.progress.v1';

const STEP = { ArrowUp: 0, up: 0, ArrowDown: 1, down: 1, ArrowLeft: 2, left: 2, ArrowRight: 3, right: 3 };
const DELTA = [[0, -1], [0, 1], [-1, 0], [1, 0]];
const CONVEYOR_DIR = { '>': 3, '<': 2, '^': 0, 'v': 1 };
const PLATE_COLOR = { '1': 0, '2': 1, '3': 2 };
const GATE_COLOR = { 'A': 0, 'B': 1, 'C': 2 };

export function defaultProgress(n) {
  const arr = [];
  for (let i = 0; i < n; i++) arr.push({ cleared: false, bestMoves: 0, stars: 0 });
  return arr;
}

const cellKey = (c, r) => c + ':' + r;
const pairSort = (a, b) => (a[0] - b[0]) || (a[1] - b[1]);
const clonePairs = (list) => list.map((p) => [p[0], p[1]]);

function parseLevel(raw) {
  const rows = raw.rows.slice();
  const cols = rows.reduce((m, r) => Math.max(m, r.length), 0);
  const model = {
    id: raw.id, name: raw.name, par: raw.par, hints: raw.hints.slice(), rows, cols, rowsN: rows.length,
    wall: new Set(), plateCells: [], plateByColor: [[], [], []], gateCells: new Map(), belt: new Map(),
    portalA: null, portalB: null, portalAt: new Map(), cogCells: [], crateCells: [], startCell: null, exitCell: null,
  };
  rows.forEach((line, r) => {
    if (line.length !== cols) throw new Error('level ' + raw.id + ': ragged row ' + r);
    for (let c = 0; c < cols; c++) {
      const ch = line[c];
      const k = cellKey(c, r);
      if (ch === '#') model.wall.add(k);
      else if (ch === '@') model.startCell = [c, r];
      else if (ch === 'G') model.crateCells.push([c, r]);
      else if (ch === '*') model.cogCells.push([c, r]);
      else if (ch === 'E') model.exitCell = [c, r];
      else if (ch in CONVEYOR_DIR) model.belt.set(k, CONVEYOR_DIR[ch]);
      else if (ch in PLATE_COLOR) { const col = PLATE_COLOR[ch]; model.plateCells.push({ c, r, col }); model.plateByColor[col].push([c, r]); }
      else if (ch in GATE_COLOR) model.gateCells.set(k, GATE_COLOR[ch]);
      else if (ch === 'a') { model.portalA = [c, r]; model.portalAt.set(k, 'a'); }
      else if (ch === 'b') { model.portalB = [c, r]; model.portalAt.set(k, 'b'); }
      else if (ch !== '.') throw new Error('level ' + raw.id + ': unknown tile ' + ch);
    }
  });
  model.crateCells.sort(pairSort);
  model.cogCells.sort(pairSort);
  return model;
}

export function parseLevels(rawLevels) {
  return rawLevels.map(parseLevel);
}

function gatesState(model, crates) {
  const occupied = new Set(crates.map((p) => cellKey(p[0], p[1])));
  return [0, 1, 2].map((col) => {
    const pls = model.plateByColor[col];
    if (pls.length > 0) return pls.every((p) => occupied.has(cellKey(p[0], p[1])));
    for (const g of model.gateCells.values()) if (g === col) return false;
    return true;
  });
}

function gateShut(model, c, r, crates) {
  const gcol = model.gateCells.get(cellKey(c, r));
  if (gcol === undefined) return false;
  return !gatesState(model, crates)[gcol];
}

function inGrid(model, c, r) { return c >= 0 && c < model.cols && r >= 0 && r < model.rowsN; }
function crateAt(crates, c, r) { return crates.some((p) => p[0] === c && p[1] === r); }

function emptyProgress(n) { return defaultProgress(n); }
function cleanProgress(src, n) {
  const out = emptyProgress(n);
  if (!Array.isArray(src)) return out;
  for (let i = 0; i < n && i < src.length; i++) {
    const e = src[i];
    if (!e || typeof e !== 'object') continue;
    if (!e.cleared) continue;
    const stars = Math.min(3, Math.max(0, Math.trunc(Number(e.stars) || 0)));
    const best = Math.max(0, Math.trunc(Number(e.bestMoves) || 0));
    out[i] = { cleared: true, bestMoves: best, stars };
  }
  return out;
}

// ---- pure helpers on the flat state S --------------------------------------
function freshFields(S, idx) {
  const model = S.levels[idx];
  S.levelIdx = idx;
  S.stateName = 'playing';
  S.moves = 0;
  S.player = [model.startCell[0], model.startCell[1]];
  S.crates = clonePairs(model.crateCells);
  S.cogs = clonePairs(model.cogCells);
  S.undo = [];
  S.redo = [];
  S.hintsLeft = 3;
  S.hintText = '';
  S.statusText = 'READY';
  S.lastEvent = 'start';
  S.cleared = false;
  S.stars = 0;
  S.model = model;
  return S;
}

function historyEntry(S) { return { player: [S.player[0], S.player[1]], crates: clonePairs(S.crates), cogs: clonePairs(S.cogs), moves: S.moves }; }
function loadHistory(S, h) { S.player = [h.player[0], h.player[1]]; S.crates = clonePairs(h.crates); S.cogs = clonePairs(h.cogs); S.moves = h.moves; }

function tryMove(S, dirIdx) {
  if (S.stateName !== 'playing' || !S.model) return 'blocked';
  const model = S.model;
  if (S.cleared) return 'blocked';
  const [dc, dr] = DELTA[dirIdx];
  const pc = S.player[0], pr = S.player[1];
  const tc = pc + dc, tr = pr + dr;
  const reject = () => { S.statusText = 'BLOCKED'; S.lastEvent = 'blocked'; return 'blocked'; };
  if (!inGrid(model, tc, tr) || model.wall.has(cellKey(tc, tr))) return reject();
  if (gateShut(model, tc, tr, S.crates)) return reject();
  let nextCrates = S.crates;
  let kind = 'move';
  if (crateAt(S.crates, tc, tr)) {
    const uc = tc + dc, ur = tr + dr;
    if (!inGrid(model, uc, ur) || model.wall.has(cellKey(uc, ur))) return reject();
    if (crateAt(S.crates, uc, ur)) return reject();
    if (gateShut(model, uc, ur, S.crates)) return reject();
    if (uc === model.exitCell[0] && ur === model.exitCell[1]) return reject();
    if (model.portalAt.has(cellKey(uc, ur))) return reject();
    if (model.gateCells.has(cellKey(uc, ur))) return reject();
    nextCrates = S.crates.map((p) => [p[0], p[1]]);
    const idx = nextCrates.findIndex((p) => p[0] === tc && p[1] === tr);
    nextCrates[idx] = [uc, ur];
    nextCrates.sort(pairSort);
    kind = 'push';
  }
  let c = tc, r = tr;
  if (gateShut(model, c, r, nextCrates)) return reject();
  let cogs = clonePairs(S.cogs);
  const pickCog = (cc, rr) => { const i = cogs.findIndex((p) => p[0] === cc && p[1] === rr); if (i >= 0) cogs.splice(i, 1); };
  pickCog(c, r);
  const bd = model.belt.get(cellKey(c, r));
  if (bd !== undefined) {
    const [bc, br] = DELTA[bd];
    const nc = c + bc, nr = r + br;
    if (inGrid(model, nc, nr) && !model.wall.has(cellKey(nc, nr)) && !crateAt(nextCrates, nc, nr) && !gateShut(model, nc, nr, nextCrates)) {
      c = nc; r = nr;
      pickCog(c, r);
    }
  }
  const portal = model.portalAt.get(cellKey(c, r));
  if (portal === 'a' && model.portalB) { c = model.portalB[0]; r = model.portalB[1]; pickCog(c, r); }
  else if (portal === 'b' && model.portalA) { c = model.portalA[0]; r = model.portalA[1]; pickCog(c, r); }
  if (gateShut(model, c, r, nextCrates)) return reject();
  // commit
  S.undo = S.undo.concat([historyEntry(S)]);
  S.redo = [];
  S.player = [c, r];
  S.crates = nextCrates;
  S.cogs = cogs.sort(pairSort);
  S.moves += 1;
  const onExit = c === model.exitCell[0] && r === model.exitCell[1];
  if (onExit && cogs.length === 0) {
    S.cleared = true;
    S.stateName = 'cleared';
    S.stars = S.moves <= model.par ? 3 : (S.moves <= model.par + 4 ? 2 : 1);
    const old = S.progress[S.levelIdx];
    const bestMoves = old.cleared && old.bestMoves > 0 ? Math.min(old.bestMoves, S.moves) : S.moves;
    S.progress = S.progress.map((p, i) => (i === S.levelIdx ? { cleared: true, bestMoves, stars: Math.max(old.stars, S.stars) } : { ...p }));
    S.statusText = 'CLEARED';
    S.lastEvent = 'cleared';
    if (typeof S.onProgress === 'function') S.onProgress(S.progress.map((p) => ({ ...p })));
    return 'cleared';
  }
  if (onExit) { S.statusText = 'NEED COGS'; S.lastEvent = 'need_cogs'; return 'need_cogs'; }
  S.statusText = kind === 'push' ? 'PUSHED' : 'MOVED';
  S.lastEvent = kind;
  return kind;
}

function tryUndo(S) {
  if (S.stateName !== 'playing' || S.cleared || S.undo.length === 0) return null;
  const cur = historyEntry(S);
  const prev = S.undo[S.undo.length - 1];
  S.undo = S.undo.slice(0, -1);
  S.redo = S.redo.concat([cur]);
  loadHistory(S, prev);
  S.statusText = 'UNDONE'; S.lastEvent = 'undo';
  return 'undo';
}

function tryRedo(S) {
  if (S.stateName !== 'playing' || S.cleared || S.redo.length === 0) return null;
  const cur = historyEntry(S);
  const nxt = S.redo[S.redo.length - 1];
  S.redo = S.redo.slice(0, -1);
  S.undo = S.undo.concat([cur]);
  loadHistory(S, nxt);
  S.statusText = 'REDONE'; S.lastEvent = 'redo';
  return 'redo';
}

function tryReset(S) {
  if (S.levelIdx < 0 || (S.stateName !== 'playing' && S.stateName !== 'cleared')) return null;
  freshFields(S, S.levelIdx);
  S.statusText = 'READY'; S.lastEvent = 'reset';
  return 'reset';
}

function tryHint(S) {
  if (S.stateName !== 'playing' || S.cleared) return null;
  if (S.hintsLeft <= 0) {
    S.statusText = 'NO HINTS LEFT'; S.lastEvent = 'hint_empty';
    return 'hint_empty';
  }
  S.hintsLeft -= 1;
  S.hintText = S.model.hints[2 - S.hintsLeft];
  S.statusText = 'HINT: ' + S.hintText;
  S.lastEvent = 'hint';
  return 'hint';
}

function enterLevel(S, n) {
  const idx = Math.trunc(Number(n)) - 1;
  if (!(idx >= 0 && idx < S.levels.length)) return null;
  freshFields(S, idx);
  return S.stateName;
}

function goTitle(S) { S.stateName = 'title'; S.levelIdx = -1; S.model = null; S.statusText = 'READY'; S.lastEvent = 'title'; S.cleared = false; return S.stateName; }
function goLevels(S) { S.stateName = 'levels'; S.levelIdx = -1; S.model = null; S.statusText = 'READY'; S.lastEvent = 'level_select'; S.cleared = false; return S.stateName; }

function nextLevelOrTitle(S) {
  if (S.stateName !== 'cleared') return null;
  if (S.levelIdx < S.levels.length - 1) return enterLevel(S, S.levelIdx + 2);
  return goTitle(S);
}

function project(S) {
  const active = (S.stateName === 'playing' || S.stateName === 'cleared') && S.levelIdx >= 0 && S.model;
  const model = active ? S.model : null;
  const gates = active ? gatesState(model, S.crates) : [true, true, true];
  const progress = S.progress.map((p) => ({ cleared: !!p.cleared, bestMoves: p.bestMoves, stars: p.stars }));
  let clearedCount = 0, totalStars = 0;
  for (const p of progress) { if (p.cleared) clearedCount++; totalStars += p.stars; }
  const cogTotal = model ? model.cogCells.length : 0;
  return {
    version: VERSION,
    state: S.stateName,
    tick: S.tick,
    level: active ? S.levelIdx + 1 : 0,
    levelName: model ? model.name : '',
    cols: model ? model.cols : 0,
    rows: model ? model.rowsN : 0,
    grid: model ? model.rows.slice() : [],
    player: active ? { col: S.player[0], row: S.player[1] } : null,
    crates: active ? clonePairs(S.crates) : [],
    cogsRemaining: active ? clonePairs(S.cogs) : [],
    cogTotal,
    cogGot: active ? cogTotal - S.cogs.length : 0,
    gatesOpen: gates,
    moves: active ? S.moves : 0,
    par: model ? model.par : 0,
    stars: active ? S.stars : 0,
    starsBest: active ? progress[S.levelIdx].stars : 0,
    undoCount: active ? S.undo.length : 0,
    redoCount: active ? S.redo.length : 0,
    hintsLeft: active ? S.hintsLeft : 0,
    hintText: active ? S.hintText : '',
    statusText: S.statusText,
    lastEvent: S.lastEvent,
    cleared: active ? S.cleared : false,
    clearedCount,
    totalStars,
    progress,
  };
}

export function createSim(opts = {}) {
  const levels = opts.levels;
  const S = {
    levels, model: null, stateName: 'title', levelIdx: -1, tick: 0, moves: 0, player: null, crates: [], cogs: [],
    undo: [], redo: [], hintsLeft: 0, hintText: '', statusText: 'READY', lastEvent: 'title', cleared: false, stars: 0,
    progress: cleanProgress(opts.progress, levels.length), onProgress: (opts.hooks && opts.hooks.onProgress) || null,
  };
  const DIR_INDEX = STEP;
  return {
    version: VERSION,
    get state() { return S.stateName; },
    get progress() { return S.progress; },
    get tick() { return S.tick; },
    move(dir) {
      const idx = typeof dir === 'number' ? dir : DIR_INDEX[dir];
      if (idx === undefined) return 'blocked';
      return tryMove(S, idx);
    },
    undo() { return tryUndo(S); },
    redo() { return tryRedo(S); },
    resetLevel() { return tryReset(S); },
    hint() { return tryHint(S); },
    startLevel(n) { return enterLevel(S, n); },
    toTitle() { return goTitle(S); },
    openLevels() { return goLevels(S); },
    nextAfterClear() { return nextLevelOrTitle(S); },
    addTicks(n) { S.tick += Math.max(0, Math.floor(n)); return S.tick; },
    setProgress(p) { S.progress = cleanProgress(p, levels.length); },
    snapshot() { return project(S); },
  };
}
