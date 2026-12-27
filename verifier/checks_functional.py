# -*- coding: utf-8 -*-
"""F01-F16: functional checks for Gearworks requirements R1-R16 (task/TASK.md)."""
import gwmodel as GM
from common import (require, cmp_golden, CheckFail, PROGRESS_KEY, NLEVELS,
                    KEY_FOR_DIR, KEY_FOR_DIR_WASD)
from checks_goldens import model_view, state_view, replay_optimal

DIRS = ["up", "down", "left", "right"]


def check_state(pg, lv, st, label):
    snap = pg.st()
    mv, gv = model_view(lv, st), state_view(snap)
    diffs = cmp_golden(gv, mv)
    require(not diffs, f"{label}: " + "; ".join(diffs[:5]))
    return snap


def do_moves(pg, lv, st, dirs, wasd=False, label="move"):
    keys = KEY_FOR_DIR_WASD if wasd else KEY_FOR_DIR
    for i, d in enumerate(dirs):
        pg.press(keys[d])
        st, _ev = GM.resolve_move(lv, st, d)
        check_state(pg, lv, st, f"{label}[{i + 1}] {d}")
    return st


# ============================================================ R1 input & contract basics
def f01(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    lv = GM.get_level(1)
    # title ignores movement keys
    for c in ("ArrowRight", "KeyD", "ArrowDown", "KeyS"):
        pg.press(c)
    s = pg.st()
    require(s["state"] == "title" and s["level"] == 0 and s["moves"] == 0, f"movement keys on title must be ignored: {s['state']} level={s['level']}")
    pg.press("Enter")
    st = GM.fresh(lv)
    check_state(pg, lv, st, "Enter start")
    # arrows
    pg.press("ArrowRight"); st, _ = GM.resolve_move(lv, st, "right"); check_state(pg, lv, st, "ArrowRight")
    # WASD
    pg.press("KeyS"); st, _ = GM.resolve_move(lv, st, "down"); check_state(pg, lv, st, "KeyS")
    require(st.player == (3, 3), f"precondition (3,3), got {st.player}")
    # closed gate blocks (gate A at (4,3) is closed: plate not covered yet)
    pg.press("KeyD"); st, _ = GM.resolve_move(lv, st, "right"); snap = check_state(pg, lv, st, "KeyD into closed gate")
    require(snap["statusText"] == "BLOCKED" and snap["moves"] == 2, f"closed gate must block and keep moves=2: {snap['statusText']} moves={snap['moves']}")
    # key repeat is ignored (synthetic repeat keydown)
    pg.sync_keydown("ArrowUp", repeat=True)
    check_state(pg, lv, st, "repeat keydown ignored")
    pg.sync_keydown("KeyW", repeat=True)
    check_state(pg, lv, st, "repeat WASD ignored")
    # normal keydowns still work after repeats (arrows + WASD)
    pg.press("ArrowUp"); st, _ = GM.resolve_move(lv, st, "up"); check_state(pg, lv, st, "ArrowUp after repeats")
    pg.press("KeyA"); st, _ = GM.resolve_move(lv, st, "left"); check_state(pg, lv, st, "KeyA")
    pg.press("KeyW"); st, _ = GM.resolve_move(lv, st, "up"); check_state(pg, lv, st, "KeyW")
    return {"keys": ["arrows", "WASD"], "repeat_ignored": True, "moves": st.moves}


# ============================================================ R2 pushing
def f02(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv = GM.get_level(1)
    pg.start_level(1)
    st = GM.fresh(lv)
    st = do_moves(pg, lv, st, ["down"], label="L1")
    snap = pg.st()
    require(snap["crates"] == [[2, 4]] and snap["statusText"] == "PUSHED" and snap["lastEvent"] == "push" and snap["moves"] == 1,
            f"push onto plate must set crates [[2,4]], PUSHED, moves 1: {snap['crates']} {snap['statusText']} {snap['moves']}")
    st = do_moves(pg, lv, st, ["down"], label="L1 wall-push")
    snap = pg.st()
    require(snap["statusText"] == "BLOCKED" and snap["moves"] == 1 and snap["player"] == {"col": 2, "row": 3}, f"push into wall must be blocked without move: {snap['statusText']} moves={snap['moves']}")
    st = do_moves(pg, lv, st, ["right", "left"], label="L1 follow")
    # L4: crates cannot be pushed into portals
    lv4 = GM.get_level(4)
    pg.start_level(4)
    st4 = GM.fresh(lv4)
    st4 = do_moves(pg, lv4, st4, ["right", "right", "down", "left", "left", "up", "left", "down", "down"], label="L4 route")
    snap = pg.st()
    require(snap["crates"] == [[1, 5], [4, 5]] and snap["moves"] == 9, f"L4 route precondition wrong: crates={snap['crates']} moves={snap['moves']}")
    st4 = do_moves(pg, lv4, st4, ["down"], label="L4 portal-push")
    snap = pg.st()
    require(snap["statusText"] == "BLOCKED" and snap["moves"] == 9 and snap["crates"] == [[1, 5], [4, 5]], f"pushing a crate into portal a must be blocked: {snap['statusText']} moves={snap['moves']} crates={snap['crates']}")
    return {"pushed_onto_plate": True, "wall_push_blocked": True, "portal_push_blocked": True}


# ============================================================ R3 plates & gates
def f03(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv = GM.get_level(1)
    pg.start_level(1); st = GM.fresh(lv)
    snap = pg.st()
    require(snap["gatesOpen"] == [False, True, True], f"L1 starts with gate color 1 closed: {snap['gatesOpen']}")
    st = do_moves(pg, lv, st, ["right", "down"], label="L1 approach")
    st = do_moves(pg, lv, st, ["right"], label="L1 closed-gate")
    snap = pg.st()
    require(snap["statusText"] == "BLOCKED" and snap["player"] == {"col": 3, "row": 3}, f"closed gate A must block the player: {snap['player']} {snap['statusText']}")
    # open gate by pushing crate onto plate, then walk through it
    pg.start_level(1); st = GM.fresh(lv)
    st = do_moves(pg, lv, st, ["down"], label="L1 cover plate")
    snap = pg.st()
    require(snap["gatesOpen"] == [True, True, True], f"covering plate 1 must open gate color 1: {snap['gatesOpen']}")
    st = do_moves(pg, lv, st, ["right", "right"], label="L1 through gate")
    snap = pg.st()
    require(snap["player"] == {"col": 4, "row": 3} and snap["statusText"] == "MOVED", f"player must pass the open gate cell: {snap['player']} {snap['statusText']}")
    # twin colors on L3: plate 2 opens only gate B; pushing the crate off closes it again
    lv3 = GM.get_level(3)
    pg.start_level(3); st3 = GM.fresh(lv3)
    snap = pg.st()
    require(snap["gatesOpen"] == [False, False, True], f"L3 starts [False, False, True], got {snap['gatesOpen']}")
    st3 = do_moves(pg, lv3, st3, ["left", "down", "down", "right", "right", "right"], label="L3 plate2")
    snap = pg.st()
    require(snap["gatesOpen"] == [False, True, True] and [5, 4] in snap["crates"], f"plate 2 must open only gate B: gates={snap['gatesOpen']} crates={snap['crates']}")
    st3 = do_moves(pg, lv3, st3, ["right"], label="L3 push-off")
    snap = pg.st()
    require(snap["gatesOpen"] == [False, False, True] and [6, 4] in snap["crates"], f"pushing the crate off plate 2 must close gate B again: gates={snap['gatesOpen']} crates={snap['crates']}")
    return {"L1_closed_then_open": True, "L3_twin_colors": True}


# ============================================================ R4 conveyor
def f04(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv4 = GM.get_level(4)
    pg.start_level(4); st = GM.fresh(lv4)
    st = do_moves(pg, lv4, st, ["down", "down", "down", "down"], label="L4 to portal")
    st = do_moves(pg, lv4, st, ["left"], label="L4 portal a")
    st = do_moves(pg, lv4, st, ["right"], label="L4 right chamber")
    st = do_moves(pg, lv4, st, ["up"], label="L4 up1")
    st = do_moves(pg, lv4, st, ["up"], label="L4 conveyor")
    snap = pg.st()
    require(snap["player"] == {"col": 9, "row": 4}, f"stepping on conveyor (8,4)->>(9,4) must shift the player one extra cell: {snap['player']}")
    require(snap["moves"] == 8 and snap["statusText"] == "MOVED", f"conveyor ride is part of a single move: moves={snap['moves']} status={snap['statusText']}")
    return {"conveyor_shift": [[8, 4], [9, 4]], "moves": snap["moves"]}


# ============================================================ R5 portals
def f05(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv4 = GM.get_level(4)
    pg.start_level(4); st = GM.fresh(lv4)
    st = do_moves(pg, lv4, st, ["down", "down", "down", "down"], label="L4 down")
    st = do_moves(pg, lv4, st, ["left"], label="L4 a->b")
    snap = pg.st()
    require(snap["player"] == {"col": 7, "row": 6} and snap["crates"] == [[3, 3], [4, 5]], f"stepping on a must teleport to b (7,6) and leave crates alone: {snap['player']} {snap['crates']}")
    # b -> a: step off to (8,6), then left into b teleports back to a (1,6)
    st = do_moves(pg, lv4, st, ["right"], label="L4 (8,6)")
    st = do_moves(pg, lv4, st, ["left"], label="L4 b->a")
    snap = pg.st()
    require(snap["player"] == {"col": 1, "row": 6}, f"stepping on b must teleport back to a (1,6): {snap['player']}")
    st = do_moves(pg, lv4, st, ["right"], label="L4 step off a")
    st = do_moves(pg, lv4, st, ["left"], label="L4 a->b again")
    snap = pg.st()
    require(snap["player"] == {"col": 7, "row": 6} and snap["crates"] == [[3, 3], [4, 5]], f"second a->b teleport wrong: {snap['player']} {snap['crates']}")
    return {"a_to_b": [7, 6], "b_to_a": [1, 6]}


# ============================================================ R6 cogs & locked exit
def f06(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv = GM.get_level(1)
    pg.start_level(1); st = GM.fresh(lv)
    st = do_moves(pg, lv, st, ["down", "right", "right", "right", "up", "right"], label="L1 exit locked")
    snap = pg.st()
    require(snap["player"] == {"col": 6, "row": 2} and snap["statusText"] == "NEED COGS" and snap["lastEvent"] == "need_cogs",
            f"exit with cogs remaining must report NEED COGS without clearing: {snap['player']} {snap['statusText']} {snap['lastEvent']}")
    require(snap["state"] == "playing" and not snap["cleared"] and snap["cogGot"] == 0 and snap["moves"] == 6, f"exit with cogs remaining is one move but no clear: {snap['state']} cogGot={snap['cogGot']} moves={snap['moves']}")
    require(pg.text("#hud-cogs") == "COGS 0/1" and pg.text("#hud-status") == "NEED COGS", f"HUD wrong: {pg.text('#hud-cogs')!r} / {pg.text('#hud-status')!r}")
    st = do_moves(pg, lv, st, ["left", "down", "down", "right"], label="L1 collect cog")
    snap = pg.st()
    require(snap["cogGot"] == 1 and snap["cogsRemaining"] == [] and snap["statusText"] == "MOVED", f"cog must be collected: {snap['cogGot']} {snap['cogsRemaining']} {snap['statusText']}")
    require(pg.text("#hud-cogs") == "COGS 1/1", f"HUD cogs must update: {pg.text('#hud-cogs')!r}")
    st = do_moves(pg, lv, st, ["up", "up"], label="L1 exit unlocked")
    snap = pg.st()
    require(snap["state"] == "cleared" and snap["cleared"] and snap["moves"] == 12 and snap["stars"] == 2,
            f"exit after collecting all cogs must clear with 2 stars (12 moves, par 8): state={snap['state']} moves={snap['moves']} stars={snap['stars']}")
    require(pg.visible("#screen-cleared") and pg.text("#cleared-stats") == "MOVES 12 · PAR 8 · STARS 2/3", f"cleared overlay wrong: {pg.text('#cleared-stats')!r}")
    return {"need_cogs_at_moves": 6, "cleared_at_moves": 12, "stars": 2}


# ============================================================ R7 star thresholds & progress not downgraded
def f07(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv1 = GM.get_level(1)
    p1 = GM.optimal_path(1)
    # 3 stars: exact par
    pg.start_level(1)
    snap, st, problems = replay_optimal(pg, lv1, p1, from_title=False)
    require(not problems, f"L1 optimal replay diverged: {problems[:1]}")
    require(snap["stars"] == 3 and snap["moves"] == 8 and snap["progress"][0] == {"cleared": True, "bestMoves": 8, "stars": 3}, f"par clear must give 3 stars and save best 8/3: stars={snap['stars']} progress0={snap['progress'][0]}")
    require(pg.text("#cleared-stats") == "MOVES 8 · PAR 8 · STARS 3/3", f"cleared stats text: {pg.text('#cleared-stats')!r}")
    # 2 stars: par + 2 <= par + 4 (moves 10); best progress must NOT downgrade
    pg.start_level(1)
    st_w = do_moves(pg, lv1, GM.fresh(lv1), ["right", "left"])
    snap2, st2, problems = replay_optimal(pg, lv1, p1, from_title=False, st=st_w)
    require(not problems, f"L1 +2 replay diverged: {problems[:1]}")
    require(snap2["stars"] == 2 and snap2["moves"] == 10 and snap2["starsBest"] == 3, f"par+2 must be 2 stars with starsBest 3: stars={snap2['stars']} moves={snap2['moves']} best={snap2['starsBest']}")
    require(snap2["progress"][0] == {"cleared": True, "bestMoves": 8, "stars": 3}, f"worse clear must not overwrite best progress: {snap2['progress'][0]}")
    require(pg.text("#cleared-stats") == "MOVES 10 · PAR 8 · STARS 2/3", f"cleared stats for 2 stars: {pg.text('#cleared-stats')!r}")
    # 1 star: par + 8 = 16 > par + 4
    pg.start_level(1)
    st_w = GM.fresh(lv1)
    for _ in range(4):
        st_w = do_moves(pg, lv1, st_w, ["right", "left"])
    snap3, st3, problems = replay_optimal(pg, lv1, p1, from_title=False, st=st_w)
    require(not problems, f"L1 +8 replay diverged: {problems[:1]}")
    require(snap3["stars"] == 1 and snap3["moves"] == 16, f"par+8 must be 1 star with 16 moves: stars={snap3['stars']} moves={snap3['moves']}")
    require(pg.text("#cleared-stats") == "MOVES 16 · PAR 8 · STARS 1/3", f"cleared stats for 1 star: {pg.text('#cleared-stats')!r}")
    require(snap3["progress"][0] == {"cleared": True, "bestMoves": 8, "stars": 3}, f"best progress kept after bad clear: {snap3['progress'][0]}")
    # L2 with par+2 (11+2=13) -> 2 stars, progress[1] saved
    lv2 = GM.get_level(2)
    pg.start_level(2)
    st_w2 = do_moves(pg, lv2, GM.fresh(lv2), ["right", "left"])
    snap4, st4, problems = replay_optimal(pg, lv2, GM.optimal_path(2), from_title=False, st=st_w2)
    require(not problems, f"L2 +2 replay diverged: {problems[:1]}")
    require(snap4["stars"] == 2 and snap4["moves"] == 13 and snap4["progress"][1] == {"cleared": True, "bestMoves": 13, "stars": 2},
            f"L2 par+2 must give 2 stars & save progress: stars={snap4['stars']} moves={snap4['moves']} p1={snap4['progress'][1]}")
    return {"stars": {"par": 3, "par+2": 2, "par+8": 1, "L2_par+2": 2}, "best_kept": [8, 3]}


# ============================================================ R8 undo / redo
def f08(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv = GM.get_level(1)
    pg.start_level(1); st = GM.fresh(lv)
    seq = ["down", "right", "right", "left"]
    st = do_moves(pg, lv, st, seq, label="undoable")
    require(st.moves == 4 and len(st.history) == 4, "model precondition")
    # 5 undos (4 effective + 1 no-op)
    for i in range(5):
        pg.press("KeyZ")
        st = GM.undo(lv, st)
        check_state(pg, lv, st, f"undo {i + 1}")
        snap = pg.st()
        exp_status = "UNDONE" if i < 4 else "UNDONE"
        require(snap["statusText"] == exp_status, f"undo must set status UNDONE: {snap['statusText']}")
        if i == 3:
            require(snap["moves"] == 0 and snap["undoCount"] == 0 and snap["redoCount"] == 4 and snap["crates"] == [[2, 3]], f"after 4 undos must be back at start: {snap['moves']} u={snap['undoCount']} r={snap['redoCount']} crates={snap['crates']}")
        if i == 4:
            require(snap["moves"] == 0 and snap["redoCount"] == 4, "undo with empty history must be a no-op")
    # 5 redos (4 effective + 1 no-op)
    for i in range(5):
        pg.press("KeyY")
        st = GM.redo(lv, st)
        check_state(pg, lv, st, f"redo {i + 1}")
        snap = pg.st()
        require(snap["statusText"] == "REDONE", f"redo must set status REDONE: {snap['statusText']}")
        if i == 3:
            require(snap["moves"] == 4 and snap["undoCount"] == 4 and snap["redoCount"] == 0 and snap["player"] == {"col": 3, "row": 3}, f"after 4 redos must be back at move 4: {snap['moves']} u={snap['undoCount']} r={snap['redoCount']} player={snap['player']}")
        if i == 4:
            require(snap["moves"] == 4 and snap["redoCount"] == 0, "redo with empty stack must be a no-op")
    # undo twice, then a new move clears the redo stack
    for _ in range(2):
        pg.press("KeyZ"); st = GM.undo(lv, st)
    check_state(pg, lv, st, "undo x2 again")
    require(pg.st()["redoCount"] == 2 and pg.st()["undoCount"] == 2, "precondition redo 2 / undo 2")
    pg.press("ArrowDown"); st, _ = GM.resolve_move(lv, st, "down")
    snap = check_state(pg, lv, st, "new move after undo")
    require(snap["redoCount"] == 0 and snap["undoCount"] == 3 and snap["moves"] == 3, f"a new move must clear the redo stack: r={snap['redoCount']} u={snap['undoCount']} moves={snap['moves']}")
    # undo / redo are disabled once the level is cleared
    pg.start_level(1)
    snap, st, problems = replay_optimal(pg, lv, GM.optimal_path(1), from_title=False)
    require(snap["state"] == "cleared" and snap["undoCount"] == 8 and snap["redoCount"] == 0, "cleared precondition")
    pg.press("KeyZ"); s2 = pg.st()
    require(s2["state"] == "cleared" and s2["moves"] == 8 and s2["player"]["col"] == 6 and pg.visible("#screen-cleared"), "undo in cleared state must do nothing")
    pg.press("KeyY"); s3 = pg.st()
    require(s3["state"] == "cleared" and s3["moves"] == 8, "redo in cleared state must do nothing")
    return {"undo_redo": True, "redo_cleared_by_move": True, "cleared_disables": True}


# ============================================================ R8b reset
def f09(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    lv = GM.get_level(3)
    pg.start_level(3); st = GM.fresh(lv)
    st = do_moves(pg, lv, st, ["left", "down", "down", "right", "right"], label="pre-reset")
    pg.press("KeyH")
    before = pg.st()
    require(before["moves"] == 5 and before["hintsLeft"] == 2 and before["undoCount"] == 5, f"precondition for reset: moves={before['moves']} hints={before['hintsLeft']} undo={before['undoCount']}")
    tick0 = before["tick"]
    pg.press("KeyR")
    snap = pg.st()
    exp = GM.fresh(lv)
    require(snap["player"] == {"col": lv.start[0], "row": lv.start[1]} and snap["crates"] == [list(p) for p in lv.crates0] and snap["cogsRemaining"] == [list(p) for p in lv.cogs],
            f"R must restore player/crates/cogs: {snap['player']} {snap['crates']} {snap['cogsRemaining']}")
    require(snap["moves"] == 0 and snap["undoCount"] == 0 and snap["redoCount"] == 0 and snap["hintsLeft"] == 3 and snap["hintText"] == "", f"R must reset counters/hints/history: moves={snap['moves']} u={snap['undoCount']} r={snap['redoCount']} hints={snap['hintsLeft']}")
    require(snap["statusText"] == "READY" and snap["lastEvent"] == "reset" and snap["state"] == "playing" and snap["tick"] == tick0, f"R must set READY/reset and keep tick: {snap['statusText']} {snap['lastEvent']} tick {snap['tick']} vs {tick0}")
    require(snap["gatesOpen"] == lv.gates_open(exp.crates) and snap["stars"] == 0, "R must recompute gates and clear stars")
    # R also works from the cleared overlay: it restarts the same level
    pg.start_level(1)
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False)
    require(snap["state"] == "cleared", "cleared precondition")
    pg.press("KeyR"); s2 = pg.st()
    require(s2["state"] == "playing" and s2["level"] == 1 and s2["moves"] == 0 and s2["cleared"] is False and pg.hidden("#screen-cleared"), f"R on cleared must restart the level: state={s2['state']} moves={s2['moves']}")
    return {"reset_clean": True, "reset_from_cleared": True}


# ============================================================ R8c hints
def f10(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    pg.start_level(1)
    hints = GM.get_level(1).hints
    for i in range(3):
        pg.press("KeyH")
        s = pg.st()
        require(s["hintsLeft"] == 2 - i and s["hintText"] == hints[i], f"hint {i + 1}: hintsLeft={s['hintsLeft']} hintText={s['hintText']!r}")
        require(s["statusText"] == "HINT: " + hints[i] and s["lastEvent"] == "hint" and pg.text("#hud-status") == "HINT: " + hints[i], f"hint status/HUD wrong: {s['statusText']!r} / {pg.text('#hud-status')!r}")
        require(s["moves"] == 0 and s["undoCount"] == 0 and pg.text("#hud-hints") == f"HINTS {2 - i}", "hints must not move the player or change history, and HUD must update")
    pg.press("KeyH")
    s = pg.st()
    require(s["hintsLeft"] == 0 and s["statusText"] == "NO HINTS LEFT" and s["lastEvent"] == "hint_empty" and s["hintText"] == hints[2], f"4th hint must report NO HINTS LEFT and keep the last text: {s['statusText']} {s['hintText']!r}")
    require(pg.text("#hud-hints") == "HINTS 0", "HUD hints must show 0")
    pg.press("KeyR"); pg.press("KeyH")
    s = pg.st()
    require(s["hintsLeft"] == 2 and s["hintText"] == hints[0] and s["statusText"] == "HINT: " + hints[0], f"R must refill hints: {s['hintsLeft']} {s['hintText']!r}")
    # hints are ignored on title
    pg.call("toTitle"); pg.press("KeyH")
    s = pg.st()
    require(s["state"] == "title" and s["hintsLeft"] == 0, "H on title must be ignored")
    return {"hints": 3, "texts_match": True}


# ============================================================ R9 level flow
def f11(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    # title -> L -> level select -> click level 1
    pg.press("KeyL")
    require(pg.st()["state"] == "levels" and pg.visible("#screen-levels"), "L on title must open the level select")
    pg.click("#lvl-btn-1")
    require(pg.st()["state"] == "playing" and pg.st()["level"] == 1, "#lvl-btn-1 must start level 1")
    # solve L1 -> cleared -> Enter -> L2 fresh
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False)
    require(not problems and snap["state"] == "cleared", f"L1 clear failed: {problems[:1]}")
    pg.press("Enter")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 2 and s["moves"] == 0 and s["crates"] == [[2, 3]] and s["hintsLeft"] == 3 and s["statusText"] == "READY" and s["lastEvent"] == "start" and s["undoCount"] == 0, f"Enter on cleared must start a fresh level 2: {s['level']} moves={s['moves']} status={s['statusText']}")
    # solve L2 -> cleared -> L -> levels -> Esc -> title
    snap, st, problems = replay_optimal(pg, GM.get_level(2), GM.optimal_path(2), wasd=True, from_title=False)
    require(not problems and snap["state"] == "cleared", f"L2 clear failed: {problems[:1]}")
    pg.press("KeyL")
    require(pg.st()["state"] == "levels", "L on cleared must open level select")
    pg.press("Escape")
    require(pg.st()["state"] == "title" and pg.visible("#screen-title"), "Escape in level select must return to title")
    # #btn-start starts the first unfinished level (3)
    pg.click("#btn-start")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 3 and s["moves"] == 0, f"#btn-start must continue with the first unfinished level (3), got level {s['level']}")
    # Enter on title also picks the first unfinished level (still 3); solve L3 and Enter advances to L4
    pg.call("toTitle"); pg.press("Enter")
    require(pg.st()["level"] == 3, f"Enter on title must pick level 3, got {pg.st()['level']}")
    snap, st, problems = replay_optimal(pg, GM.get_level(3), GM.optimal_path(3), from_title=False)
    require(not problems and snap["state"] == "cleared", f"L3 clear failed: {problems[:1]}")
    pg.press("Enter")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 4 and s["moves"] == 0, f"Enter on cleared L3 must start L4: {s['state']} L{s['level']}")
    # openLevels + click level 5, solve, btn-next label, btn-replay resets
    pg.call("openLevels"); pg.click("#lvl-btn-5")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 5 and s["cols"] == 13 and s["rows"] == 8, f"level select button 5 must start level 5: {s['level']} {s['cols']}x{s['rows']}")
    snap, st, problems = replay_optimal(pg, GM.get_level(5), GM.optimal_path(5), from_title=False)
    require(not problems and snap["state"] == "cleared" and snap["stars"] == 3, f"L5 clear failed: {problems[:1]}")
    require(pg.text("#btn-next") == "完成 (Enter)", f"after clearing level 5 #btn-next must read '完成 (Enter)', got {pg.text('#btn-next')!r}")
    require(pg.text("#cleared-title") == "LEVEL 5 CLEARED" and pg.text("#cleared-stats") == "MOVES 26 · PAR 26 · STARS 3/3", f"L5 overlay texts wrong: {pg.text('#cleared-title')!r} / {pg.text('#cleared-stats')!r}")
    pg.click("#btn-replay")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 5 and s["moves"] == 0 and s["cleared"] is False and s["clearedCount"] == 4 and s["totalStars"] == 12, f"#btn-replay must restart level 5 keeping progress: state={s['state']} clearedCount={s['clearedCount']} totalStars={s['totalStars']}")
    # #btn-start now continues with level 4 (first unfinished)
    pg.call("toTitle"); pg.click("#btn-start")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 4, f"after clearing 1,2,3,5 the first unfinished level is 4, got {s['level']}")
    require(pg.text("#title-progress") == "CLEARED 4/5 · STARS 12", f"title progress text wrong: {pg.text('#title-progress')!r}")
    return {"flow": "L1 Enter L2 L/Esc start->L3 clear Enter->L4 openLevels->L5 replay->L5 start->L4", "cleared": 4, "stars": 12}


# ============================================================ R10 progress persistence
def f12(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    pg.start_level(1)
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False)
    require(not problems and snap["state"] == "cleared", "L1 clear precondition")
    raw = pg.storage(PROGRESS_KEY)
    require(isinstance(raw, dict) and raw.get("version") == 1 and isinstance(raw.get("levels"), list) and len(raw["levels"]) == 5, f"localStorage {PROGRESS_KEY} shape wrong: {raw}")
    require(raw["levels"][0] == {"cleared": True, "bestMoves": 8, "stars": 3} and all(x == {"cleared": False, "bestMoves": 0, "stars": 0} for x in raw["levels"][1:]), f"stored levels wrong: {raw['levels']}")
    require(isinstance(raw.get("updatedAt"), str) and len(raw["updatedAt"]) >= 10 and "T" in raw["updatedAt"], f"updatedAt must be an ISO timestamp: {raw.get('updatedAt')!r}")
    # reload -> title shows persisted progress & level buttons
    pg.reload(); pg.manual()
    require(pg.st()["state"] == "title" and pg.text("#title-progress") == "CLEARED 1/5 · STARS 3", f"after reload title progress wrong: {pg.text('#title-progress')!r}")
    pg.press("KeyL")
    require(pg.text("#lvl-btn-1") == "LEVEL 1 · 3/3" and pg.text("#lvl-btn-2") == "LEVEL 2 · 0/3", f"level button texts wrong: {pg.text('#lvl-btn-1')!r} / {pg.text('#lvl-btn-2')!r}")
    # replay L1 worse (+2) -> stored best not downgraded; then clear L2 (+2) -> stored
    pg.click("#lvl-btn-1")
    st_w = do_moves(pg, GM.get_level(1), GM.fresh(GM.get_level(1)), ["right", "left"])
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False, st=st_w)
    require(snap["stars"] == 2 and snap["progress"][0] == {"cleared": True, "bestMoves": 8, "stars": 3}, "worse L1 clear must not downgrade stored progress")
    pg.start_level(2)
    st_w = do_moves(pg, GM.get_level(2), GM.fresh(GM.get_level(2)), ["right", "left"])
    snap, st, problems = replay_optimal(pg, GM.get_level(2), GM.optimal_path(2), wasd=True, from_title=False, st=st_w)
    require(snap["stars"] == 2 and snap["progress"][1] == {"cleared": True, "bestMoves": 13, "stars": 2}, f"L2 +2 clear wrong: {snap['progress'][1]}")
    raw2 = pg.storage(PROGRESS_KEY)
    require(raw2["levels"][0] == {"cleared": True, "bestMoves": 8, "stars": 3} and raw2["levels"][1] == {"cleared": True, "bestMoves": 13, "stars": 2}, f"storage after two levels wrong: {raw2['levels']}")
    pg.reload(); pg.manual()
    require(pg.text("#title-progress") == "CLEARED 2/5 · STARS 5", f"after reload CLEARED 2/5 STARS 5 expected: {pg.text('#title-progress')!r}")
    # corrupt storage -> defaults, no console errors
    pg.set_storage(PROGRESS_KEY, "{not json")
    pg.clear_console(); pg.reload(); pg.manual()
    require(pg.errors() == [], f"corrupt progress storage must not raise console errors: {pg.errors()[:2]}")
    require(pg.text("#title-progress") == "CLEARED 0/5 · STARS 0" and all(p == {"cleared": False, "bestMoves": 0, "stars": 0} for p in pg.st()["progress"]), f"corrupt storage must fall back to defaults: {pg.text('#title-progress')!r}")
    # weird values are sanitized
    weird = {"version": 1, "levels": [{"cleared": True, "stars": 99, "bestMoves": -3}, None, {"cleared": False, "stars": 3, "bestMoves": 5}, {}, {"cleared": True, "stars": "2", "bestMoves": "7"}]}
    pg.set_storage(PROGRESS_KEY, __import__("json").dumps(weird))
    pg.clear_console(); pg.reload(); pg.manual()
    s = pg.st()
    require(s["progress"] == [{"cleared": True, "bestMoves": 0, "stars": 3}, {"cleared": False, "bestMoves": 0, "stars": 0},
                              {"cleared": False, "bestMoves": 0, "stars": 0}, {"cleared": False, "bestMoves": 0, "stars": 0},
                              {"cleared": True, "bestMoves": 7, "stars": 2}],
            f"progress must be sanitized (stars 0..3, cleared:false -> zeros): {s['progress']}")
    require(pg.text("#title-progress") == "CLEARED 2/5 · STARS 5" and pg.errors() == [], f"sanitized progress display wrong: {pg.text('#title-progress')!r} errors={pg.errors()[:1]}")
    # resetProgress clears storage & state
    r = pg.call("resetProgress")
    s = pg.st()
    require(r == "title" and s["state"] == "title" and all(p == {"cleared": False, "bestMoves": 0, "stars": 0} for p in s["progress"]), "resetProgress must clear in-memory progress")
    require(pg.storage(PROGRESS_KEY) is None and pg.text("#title-progress") == "CLEARED 0/5 · STARS 0", "resetProgress must remove localStorage and reset title text")
    return {"saved": "L1 8/3, L2 13/2", "corrupt_ok": True, "sanitize_ok": True, "reset_ok": True}


# ============================================================ R11 HUD & overlay texts
def f13(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    hud = ["hud-level", "hud-moves", "hud-par", "hud-cogs", "hud-hints", "hud-status"]
    t = {i: pg.text("#" + i) for i in hud}
    require(t == {"hud-level": "LEVEL 0/5", "hud-moves": "MOVES 0", "hud-par": "PAR 0", "hud-cogs": "COGS 0/0", "hud-hints": "HINTS 0", "hud-status": "READY"}, f"title HUD wrong: {t}")
    require(pg.text("#level-name") == "Gearworks", f"title level-name must be Gearworks: {pg.text('#level-name')!r}")
    pg.start_level(1)
    t = {i: pg.text("#" + i) for i in hud}
    require(t == {"hud-level": "LEVEL 1/5", "hud-moves": "MOVES 0", "hud-par": "PAR 8", "hud-cogs": "COGS 0/1", "hud-hints": "HINTS 3", "hud-status": "READY"}, f"L1 initial HUD wrong: {t}")
    require(pg.text("#level-name") == "First Gear", f"L1 name wrong: {pg.text('#level-name')!r}")
    pg.press("ArrowDown")
    require(pg.text("#hud-moves") == "MOVES 1" and pg.text("#hud-status") == "PUSHED", f"HUD after push wrong: {pg.text('#hud-moves')!r} {pg.text('#hud-status')!r}")
    pg.press("ArrowRight"); pg.press("ArrowLeft")
    require(pg.text("#hud-status") == "MOVED", "HUD status must show MOVED")
    pg.press("KeyH")
    require(pg.text("#hud-hints") == "HINTS 2" and pg.text("#hud-status").startswith("HINT: "), f"HUD after hint wrong: {pg.text('#hud-hints')!r} {pg.text('#hud-status')!r}")
    # names of all levels
    names = []
    for n in range(1, 6):
        pg.start_level(n)
        names.append(pg.text("#level-name"))
        require(pg.text("#hud-par") == f"PAR {GM.get_level(n).par}", f"PAR for L{n} wrong: {pg.text('#hud-par')!r}")
    require(names == ["First Gear", "Conveyor", "Twin Colors", "Portal Loop", "Clocktower Core"], f"level names wrong: {names}")
    return {"hud_checked": True, "names": names}


# ============================================================ R12 URL parameters
def f14(ctx, g):
    pg, _ = ctx.new_page()
    pg.open("?level=3&manual=1")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 3 and s["moves"] == 0 and s["levelName"] == "Twin Colors", f"?level=3 must start level 3 directly: state={s['state']} level={s['level']}")
    require(pg.call("isManualClock") is True, "?manual=1 must start on the manual clock")
    t0 = s["tick"]
    pg.page.wait_for_timeout(250)
    require(pg.st()["tick"] == t0, f"manual clock must not auto-advance: tick {pg.st()['tick']} vs {t0}")
    require(pg.call("stepTicks", 60) == t0 + 60, "stepTicks must advance the manual tick")
    # reload with the same URL -> identical state & gameplay (ArrowDown x2 moves to row 4? just compare state after a move)
    pg.reload(); pg.manual()
    s1 = pg.st()
    require(s1["level"] == 3 and s1["moves"] == 0 and s1["player"] == {"col": 2, "row": 2}, f"reload ?level=3 wrong: {s1['level']} {s1['player']}")
    pg.press("ArrowDown"); pg.press("ArrowDown")
    st = GM.fresh(GM.get_level(3))
    st, _ = GM.resolve_move(GM.get_level(3), st, "down"); st, _ = GM.resolve_move(GM.get_level(3), st, "down")
    check_state(pg, GM.get_level(3), st, "?level=3 replay")
    # invalid level params fall back to title
    for q in ("?level=7", "?level=abc", "?level=0"):
        pg.open(q); pg.manual()
        require(pg.st()["state"] == "title", f"{q} must fall back to title, got {pg.st()['state']}")
    pg.open("?manual=1"); pg.manual()
    require(pg.st()["state"] == "title" and pg.call("isManualClock") is True, "?manual=1 without level must show title on the manual clock")
    pg.open("?level=5&manual=1"); pg.manual()
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 5 and s["cols"] == 13 and s["rows"] == 8, f"?level=5 must load the 13x8 level 5: {s['level']} {s['cols']}x{s['rows']}")
    return {"level_param": True, "manual_param": True, "invalid_fallback": True}


# ============================================================ R9/R10 full session + zero errors
def f15(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    pg.press("Enter")
    for n in range(1, 6):
        s = pg.st()
        require(s["state"] == "playing" and s["level"] == n and s["moves"] == 0, f"full session: expected fresh level {n}, got state={s['state']} level={s['level']} moves={s['moves']}")
        snap, st, problems = replay_optimal(pg, GM.get_level(n), GM.optimal_path(n), wasd=(n % 2 == 0), from_title=False)
        require(not problems, f"full session L{n} diverged: {problems[:1]}")
        require(snap["state"] == "cleared" and snap["stars"] == 3 and snap["clearedCount"] == n and snap["totalStars"] == 3 * n, f"full session L{n}: state={snap['state']} stars={snap['stars']} clearedCount={snap['clearedCount']} totalStars={snap['totalStars']}")
        pg.press("Enter")
    s = pg.st()
    require(s["state"] == "title" and s["clearedCount"] == 5 and s["totalStars"] == 15, f"after clearing all 5 levels Enter must return to title with 5/5 and 15 stars: {s['state']} {s['clearedCount']} {s['totalStars']}")
    require(pg.text("#title-progress") == "CLEARED 5/5 · STARS 15", f"title progress after full clear: {pg.text('#title-progress')!r}")
    raw = pg.storage(PROGRESS_KEY)
    require(all(x == {"cleared": True, "bestMoves": GM.get_level(i + 1).par, "stars": 3} for i, x in enumerate(raw["levels"])), f"stored progress after full clear wrong: {raw['levels']}")
    pg.press("KeyL")
    for i in range(1, 6):
        require(pg.text(f"#lvl-btn-{i}") == f"LEVEL {i} · 3/3", f"level button {i} after full clear wrong: {pg.text(f'#lvl-btn-{i}')!r}")
    require(pg.errors() == [], f"console errors during full playthrough: {pg.errors()[:3]}")
    return {"cleared": 5, "stars": 15, "errors": 0}


# ============================================================ R12/R13 edge cases
def f16(ctx, g):
    pg, _ = ctx.new_page()
    pg.open(); pg.manual()
    # title: undo/redo/reset/hint/move keys are all ignored
    for c in ("KeyZ", "KeyY", "KeyR", "KeyH", "ArrowUp", "ArrowLeft", "KeyS"):
        pg.press(c)
    s = pg.st()
    require(s["state"] == "title" and s["level"] == 0 and s["moves"] == 0 and pg.errors() == [], f"keys on title must be ignored: {s['state']} {s['level']} {pg.errors()[:1]}")
    # fresh level: undo/redo no-ops
    pg.start_level(1)
    base = pg.st()
    pg.press("KeyZ"); s1 = pg.st()
    require(s1["moves"] == 0 and s1["undoCount"] == 0 and s1["redoCount"] == 0 and s1["player"] == base["player"] and s1["statusText"] == "READY" and s1["lastEvent"] == "start", f"undo on fresh level must not change state: {s1['statusText']} {s1['lastEvent']}")
    pg.press("KeyY"); s2 = pg.st()
    require(s2["moves"] == 0 and s2["redoCount"] == 0 and s2["player"] == base["player"], "redo on fresh level must not change state")
    # cleared state: move keys do nothing
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False)
    require(snap["state"] == "cleared", "cleared precondition")
    for c in ("ArrowLeft", "ArrowDown", "KeyW", "KeyA", "KeyH"):
        pg.press(c)
    s = pg.st()
    require(s["state"] == "cleared" and s["moves"] == 8 and s["player"] == {"col": 6, "row": 2} and s["hintsLeft"] == 3, f"keys in cleared state must not change the board: {s['state']} moves={s['moves']} hints={s['hintsLeft']}")
    # title -> levels -> close button -> title
    pg.call("toTitle"); pg.press("KeyL"); pg.click("#btn-close-levels")
    require(pg.st()["state"] == "title", "#btn-close-levels must return to title")
    # resetProgress while playing goes to title and clears stored progress
    pg.start_level(2)
    pg.call("resetProgress")
    s = pg.st()
    require(s["state"] == "title" and s["clearedCount"] == 0 and pg.storage(PROGRESS_KEY) is None, "resetProgress from playing must go to title with cleared progress")
    require(pg.errors() == [], f"edge-case flow raised console errors: {pg.errors()[:2]}")
    return {"title_keys_ignored": True, "fresh_undo_noop": True, "cleared_keys_ignored": True, "reset_progress": True}


CHECKS = [
    ("F01", "R1_keys_arrows_wasd_repeat_ignored_title_ignored", f01),
    ("F02", "R2_push_rules_wall_and_portal_blocked", f02),
    ("F03", "R3_plates_gates_twin_colors_close_on_push_off", f03),
    ("F04", "R4_conveyor_shifts_player_one_extra_cell", f04),
    ("F05", "R5_portals_teleport_player_both_ways_crates_unaffected", f05),
    ("F06", "R6_cogs_collected_exit_locked_until_all_cogs", f06),
    ("F07", "R7_star_thresholds_and_best_progress_kept", f07),
    ("F08", "R8_undo_redo_stacks_and_cleared_disables", f08),
    ("F09", "R8_reset_level_restores_initial_state", f09),
    ("F10", "R8_hints_three_then_exhausted_reset_refills", f10),
    ("F11", "R9_level_flow_select_next_replay_start_unfinished", f11),
    ("F12", "R10_progress_persistence_sanitize_reset", f12),
    ("F13", "R11_hud_and_level_name_texts", f13),
    ("F14", "R12_url_params_level_manual", f14),
    ("F15", "R9_R10_full_five_level_session_zero_errors", f15),
    ("F16", "R13_edge_cases_title_fresh_cleared_reset_progress", f16),
]
