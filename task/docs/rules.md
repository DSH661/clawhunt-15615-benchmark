# Rules — Gearworks (`docs/rules.md`)

Deterministic turn-based grid puzzle. Every key press is one synchronous move; `tick` only drives
animations (camera bob, cog spin, player bob) and never changes rules.

## Grid legend (`js/levels.js`)

| char | meaning |
| --- | --- |
| `#` | wall (blocks player, crates, conveyor shifts) |
| `.` | floor |
| `@` | player start (floor) |
| `G` | crate / gear box (pushable, blocks movement) |
| `*` | cog (collectible; exit stays locked until all cogs are collected) |
| `E` | exit |
| `>` `<` `^` `v` | conveyor (shifts the player one extra cell in that direction, once) |
| `1` `2` `3` | pressure plates color 1/2/3 |
| `A` `B` `C` | gates color 1/2/3 (closed unless **all** plates of that color hold a crate) |
| `a` `b` | paired portals (teleport the player only, never crates) |

## One move (exact order, mirrors `verifier/gwmodel.py` and `solution/reference/js/sim.js`)

For direction `d` (up/down/left/right), target `T = player + d`:

1. **Blocked?** If `T` is out of bounds, a wall, a closed gate, or a crate that cannot be pushed →
   the move fails: `statusText='BLOCKED'`, `lastEvent='blocked'`, `moves`, history and positions unchanged.
2. **Push?** If `T` holds a crate, target `T2 = T + d` must be in bounds, not a wall, not another
   crate, not a closed gate, not the exit, not a portal, and not a gate cell (crates may never rest on
   gate cells). Otherwise the move fails as in (1). On success the crate goes to `T2` and the player to `T`.
3. **Move.** Player goes to `T`.
4. **Collect cog** at the player's cell (if any): remove it from `cogsRemaining`.
5. **Conveyor.** If the player's cell is a conveyor (`> < ^ v`), try to shift one cell along the arrow.
   The shift happens only if the destination is in bounds, not a wall, not a closed gate and has no
   crate; then collect a cog at the new cell. One shift per move, no chains.
6. **Portal.** If the player's cell is `a`/`b`, teleport to the paired portal cell and collect a cog
   there. One teleport per move.
7. **Gate check.** If the player's cell is a closed gate (possible only in pathological color setups),
   the move fails as in (1) — nothing is committed.
8. **Commit.** Push the pre-move snapshot onto the undo stack, clear the redo stack, set the new
   player/crates/cogs, `moves += 1`. Gate states are derived from crate positions after every move.
9. **Exit.** If the player is on `E`:
   * all cogs collected → `state='cleared'`, `cleared=true`, `statusText='CLEARED'`, `lastEvent='cleared'`,
     `stars = moves <= par ? 3 : moves <= par + 4 ? 2 : 1`, progress updated (best moves min, stars max);
   * otherwise → `statusText='NEED COGS'`, `lastEvent='need_cogs'` (the move still counts).
10. Otherwise `statusText = 'PUSHED'` for a push or `'MOVED'` for a plain move, `lastEvent` matches.

## Other actions

* `Z` undo / `Y` redo: restore/redo full snapshots `{player, crates, cogsRemaining, moves}`;
  status `UNDONE` / `REDONE`; no-op when the stack is empty or the level is cleared; any new move clears redo.
* `R` reset level: initial player/crates/cogs, `moves=0`, undo/redo empty, hints 3, `hintText=''`,
  `statusText='READY'`, `lastEvent='reset'`, `state='playing'`, `tick` unchanged, progress kept.
* `H` hint: 3 per level run (`hints[0]`, `hints[1]`, `hints[2]` in order); `statusText='HINT: '+text`,
  `lastEvent='hint'`; 4th press → `statusText='NO HINTS LEFT'`, `lastEvent='hint_empty'` (last hint text kept).
  Hints never move the player or touch history. `R` refills to 3.
* `Enter`: title → first unfinished level (all cleared → level 1); cleared → next level fresh (level 5 → title).
* `L`: title/cleared → level select; levels → title. `Esc`: levels → title.
* `M`: toggles the optional WebAudio beeps (off by default, never throws).
* Mouse: `#btn-start`, `#btn-levels`, `#btn-next`, `#btn-replay`, `#btn-close-levels`, `#lvl-btn-1..5`.

## Gates formula

`gatesOpen[c]` (c = 0,1,2 for colors 1,2,3):
* if color c has plates: `true` iff **every** plate of color c has a crate on it;
* else if color c has gates: `false` (gates with no plates stay closed);
* else `true`.

## Levels

| # | name | size | par (=BFS optimum) | crates | cogs | colors | special |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | First Gear | 9×6 | 8 | 1 | 1 | 1 | push onto plate, gate A |
| 2 | Conveyor | 11×7 | 11 | 1 | 1 | 1 | conveyor `>` pushes into the exit |
| 3 | Twin Colors | 11×7 | 26 | 2 | 2 | 2 | two plates/gates (A,B) |
| 4 | Portal Loop | 12×8 | 27 | 2 | 2 | 2 | portals a/b, conveyor `>`, left/right chambers |
| 5 | Clocktower Core | 13×8 | 26 | 2 | 2 | 2 | portals, conveyor, double gate shaft |

`par` equals the true BFS-optimal number of moves for every level (G02/G03 fail if par or the
optimal path replay diverges). The independent model + BFS live in `verifier/gwmodel.py`; the same
level data is duplicated there as `LEVELS_DATA` and cross-checked against the game by G01.
