# Public test contract (`docs/contract.md`)

The verifier only uses the surfaces below (plus DOM text/attributes, `localStorage`, real window
keyboard events and Playwright screenshots of the WebGL canvas). Keep them intact.

## `window.Gearworks` (available before the `load` event)

| member | description |
| --- | --- |
| `version` | string `"1.0"` |
| `getState()` | fresh JSON-serialisable snapshot (§2) |
| `startLevel(n)` | `1..5`: fresh run of level n (`state='playing'`, moves 0, undo/redo empty, hints 3, status `READY`, lastEvent `start`). Invalid n → no change, returns `null`. Returns new `state`. |
| `toTitle()` | `state='title'`, `level=0`, HUD reset, returns `state` |
| `openLevels()` | `state='levels'` (`#screen-levels`), returns `state` |
| `closeLevels()` | same as `toTitle()`, returns `state` |
| `resetProgress()` | clears in-memory progress and removes `localStorage['gw.progress.v1']`, goes to title, returns `state` |
| `stepTicks(n)` | switches to the manual clock and adds `n` to `tick`; returns the new `tick` |
| `resumeClock()` | returns to the real-time rAF clock; returns `true` |
| `isManualClock()` | boolean |

Clock rules: real-time by default (rAF adds `dt*60` ticks while any state, only for animation
`tick`); `?manual=1` or any `stepTicks()` call switches to the manual clock, where only
`stepTicks(n)` advances `tick`. Rules never depend on `tick` (moves are synchronous inside keydown).

## Snapshot shape (`getState()`)

```jsonc
{
  "version": "1.0",
  "state": "title|playing|cleared|levels",
  "tick": 0,
  "level": 0,                    // 1..5 while playing/cleared, 0 on title/levels
  "levelName": "",               // "" on title/levels
  "cols": 0, "rows": 0,          // 0 on title/levels
  "grid": [],                    // level rows (strings) while playing/cleared
  "player": {"col": 2, "row": 2},// null on title/levels
  "crates": [[2, 3]],            // sorted [col,row]
  "cogsRemaining": [[5, 4]],     // sorted [col,row]
  "cogTotal": 1, "cogGot": 0,
  "gatesOpen": [false, true, true],  // length 3 (colors 1..3)
  "moves": 0, "par": 8,
  "stars": 0,                    // this run's stars once cleared, else 0
  "starsBest": 0,                // progress[level-1].stars
  "undoCount": 0, "redoCount": 0,
  "hintsLeft": 3, "hintText": "",
  "statusText": "READY",         // READY | MOVED | PUSHED | BLOCKED | NEED COGS | CLEARED | UNDONE | REDONE | HINT: ... | NO HINTS LEFT
  "lastEvent": "start",          // start | move | push | blocked | need_cogs | cleared | undo | redo | reset | hint | hint_empty | title | level_select
  "cleared": false,
  "clearedCount": 0, "totalStars": 0,
  "progress": [{"cleared": false, "bestMoves": 0, "stars": 0}, "... 5 entries"]
}
```

On title/levels: `level=0`, `levelName=''`, `cols=rows=0`, `grid=[]`, `player=null`, `crates=[]`,
`cogsRemaining=[]`, `cogTotal=cogGot=0`, `gatesOpen=[true,true,true]`, `moves=par=stars=starsBest=0`,
`undoCount=redoCount=0`, `hintsLeft=0`, `hintText=''`, `statusText='READY'`.

## DOM contract

- `#game`: canvas `width=960 height=540`, `role="img"`, non-empty `aria-label`; CSS scales responsively
  keeping 960:540. PlayCanvas must be created with `preserveDrawingBuffer: true`.
- `#hud[aria-live="polite"]` with exact text formats:
  `#hud-level` = `LEVEL {level}/5` · `#hud-moves` = `MOVES {moves}` · `#hud-par` = `PAR {par}` ·
  `#hud-cogs` = `COGS {cogGot}/{cogTotal}` · `#hud-hints` = `HINTS {hintsLeft}` · `#hud-status` = `{statusText}`.
  On title/levels: `LEVEL 0/5`, `MOVES 0`, `PAR 0`, `COGS 0/0`, `HINTS 0`, `READY`.
- `#level-name[aria-live="polite"]`: level name while playing/cleared, `Gearworks` on title/levels.
- `#title-progress` = `CLEARED {clearedCount}/5 · STARS {totalStars}`.
- Screens (`.hidden` when not shown): `#screen-title` (h1 `Gearworks`, `.sub` mentions `PlayCanvas`,
  `#btn-start` `开始游戏`, `#btn-levels` `关卡选择 (L)`), `#screen-cleared` (`#cleared-title`
  `LEVEL {n} CLEARED`, `#cleared-stats` `MOVES {moves} · PAR {par} · STARS {stars}/3`, `#btn-next`
  `下一关 (Enter)` or `完成 (Enter)` on level 5, `#btn-replay` `重玩 (R)`), `#screen-levels`
  (h2 `Select Level`, `#lvl-btn-1..5` text `LEVEL {i} · {stars}/3`, `#btn-close-levels` `返回标题 (Esc)`).

## Keys (`window` keydown, `event.code`)

`ArrowUp/KeyW` up · `ArrowDown/KeyS` down · `ArrowLeft/KeyA` left · `ArrowRight/KeyD` right ·
`KeyZ` undo · `KeyY` redo · `KeyR` reset (also from cleared) · `KeyH` hint ·
`Enter` (title: first unfinished level; cleared: next level or title) · `KeyL`/`Escape` level select/back ·
`KeyM` audio toggle. `event.repeat === true` keydowns are ignored.

## Persistence

`localStorage['gw.progress.v1']`:
`{"version":1,"levels":[{"cleared":bool,"bestMoves":int,"stars":0..3} × 5],"updatedAt":"<ISO-8601>"}`
Read defensively (malformed JSON, missing entries, wrong types, negative values, out-of-range stars →
sanitised defaults, never an exception or console error).

## URL parameters

| param | effect |
| --- | --- |
| `level=1..5` | start directly in that level (`playing`, fresh); anything else → title |
| `manual=1` | start on the manual clock |
| `mute=1` | audio muted at start (audio is off by default anyway) |
