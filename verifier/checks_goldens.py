# -*- coding: utf-8 -*-
"""G01-G03: spec level data, BFS-optimal replays against the independent model, golden digests."""
import hashlib
import json

import gwmodel as GM
from common import require, cmp_golden, CheckFail, KEY_FOR_DIR, KEY_FOR_DIR_WASD


def model_view(lv, st):
    view = {
        "player": [st.player[0], st.player[1]],
        "crates": [[c, r] for c, r in st.crates],
        "cogsRemaining": [[c, r] for c, r in st.cogs],
        "moves": st.moves,
        "gatesOpen": lv.gates_open(st.crates),
        "statusText": st.status,
        "lastEvent": st.last_event,
        "cleared": bool(st.cleared),
        "stars": GM.stars_for(lv, st.moves) if st.cleared else 0,
        "undoCount": len(st.history),
        "redoCount": len(st.redo),
    }
    return view


def state_view(snap):
    return {
        "player": [snap["player"]["col"], snap["player"]["row"]] if snap.get("player") else None,
        "crates": snap["crates"],
        "cogsRemaining": snap["cogsRemaining"],
        "moves": snap["moves"],
        "gatesOpen": snap["gatesOpen"],
        "statusText": snap["statusText"],
        "lastEvent": snap["lastEvent"],
        "cleared": snap["cleared"],
        "stars": snap["stars"],
        "undoCount": snap["undoCount"],
        "redoCount": snap["redoCount"],
    }


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def replay_optimal(pg, lv, moves, wasd=False, from_title=True, st=None):
    """Start the level via the contract and replay `moves` with real key presses,
    comparing every step against the independent model. Returns (final snap, model state, errors).
    `st` lets the caller continue from a non-fresh model state (e.g. after wasted moves)."""
    if from_title:
        r = pg.start_level(lv.num)
        require(r == "playing", f"startLevel({lv.num}) returned {r!r}")
    keys = KEY_FOR_DIR_WASD if wasd else KEY_FOR_DIR
    if st is None:
        st = GM.fresh(lv)
    problems = []
    snap = pg.st()
    for i, d in enumerate(moves):
        pg.press(keys[d])
        nxt, ev = GM.resolve_move(lv, st, d)
        st = nxt
        snap = pg.st()
        mv, gv = model_view(lv, st), state_view(snap)
        if mv != gv:
            diffs = cmp_golden(gv, mv)
            problems.append(f"move {i + 1} ({d}): " + "; ".join(diffs[:4]))
            break
    return snap, st, problems


# ------------------------------------------------------------------ golden builders
def build_g02(ctx):
    out = {}
    for n, wasd in ((1, False), (2, True)):
        lv = GM.get_level(n)
        path = GM.optimal_path(n)
        pg, _ = ctx.new_page()
        pg.open()
        pg.manual()
        snap, st, problems = replay_optimal(pg, lv, path, wasd=wasd)
        require(not problems, f"L{n} replay diverged: {problems[:1]}")
        require(st.cleared and snap["cleared"] and snap["state"] == "cleared", f"L{n} optimal path did not clear the level")
        final = {"state": snap["state"], "level": snap["level"], "moves": snap["moves"], "stars": snap["stars"],
                 "starsBest": snap["starsBest"], "clearedCount": snap["clearedCount"], "totalStars": snap["totalStars"],
                 "progress": snap["progress"], "view": state_view(snap)}
        out[f"L{n}"] = {"digest": digest(final), "moves": snap["moves"], "stars": snap["stars"], "path": path}
    return out


def build_g03(ctx):
    out = {}
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    # start at level 3 directly; Enter advances to the next level after each clear
    pg.start_level(3)
    for n, wasd in ((3, False), (4, True), (5, False)):
        lv = GM.get_level(n)
        path = GM.optimal_path(n)
        require(pg.st()["level"] == n, f"expected to be on level {n}, got {pg.st()['level']}")
        snap, st, problems = replay_optimal(pg, lv, path, wasd=wasd, from_title=False)
        require(not problems, f"L{n} replay diverged: {problems[:1]}")
        require(st.cleared and snap["state"] == "cleared" and snap["stars"] == 3, f"L{n} must clear with 3 stars on the optimal path, got state={snap['state']} stars={snap['stars']}")
        final = {"state": snap["state"], "level": snap["level"], "moves": snap["moves"], "stars": snap["stars"],
                 "clearedCount": snap["clearedCount"], "totalStars": snap["totalStars"], "progress": snap["progress"], "view": state_view(snap)}
        out[f"L{n}"] = {"digest": digest(final), "moves": snap["moves"], "stars": snap["stars"], "path": path}
        pg.press("Enter")
    end = pg.st()
    out["session_end"] = {"state": end["state"], "clearedCount": end["clearedCount"], "totalStars": end["totalStars"]}
    return out


# ------------------------------------------------------------------ checks
def g01(ctx, g):
    spec = GM.LEVELS_DATA
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    snap = pg.st()
    require(snap["state"] == "title" and snap["level"] == 0 and snap["player"] is None and snap["grid"] == [], f"title snapshot wrong: {snap['state']} level={snap['level']}")
    require(snap["moves"] == 0 and snap["par"] == 0 and snap["cogTotal"] == 0 and snap["cogsRemaining"] == [], "title counters must be zero")
    require(snap["statusText"] == "READY" and snap["hintsLeft"] == 0 and snap["progress"] == [{"cleared": False, "bestMoves": 0, "stars": 0}] * 5, f"title progress/status wrong: {snap['progress']}")
    seen = []
    for d in spec:
        n = d["id"]
        lv = GM.get_level(n)
        fst = GM.fresh(lv)
        r = pg.call("startLevel", n)
        require(r == "playing", f"startLevel({n}) -> {r!r}")
        s = pg.st()
        diffs = []
        checks = {
            "version": "1.0", "state": "playing", "level": n, "levelName": d["name"], "cols": lv.cols_n, "rows": lv.rows_n,
            "grid": d["rows"], "par": d["par"], "moves": 0, "cogTotal": len(lv.cogs), "cogGot": 0,
            "player": {"col": lv.start[0], "row": lv.start[1]},
            "crates": [list(p) for p in lv.crates0], "cogsRemaining": [list(p) for p in lv.cogs],
            "gatesOpen": lv.gates_open(lv.crates0), "stars": 0, "starsBest": 0, "undoCount": 0, "redoCount": 0,
            "hintsLeft": 3, "hintText": "", "statusText": "READY", "lastEvent": "start", "cleared": False,
            "clearedCount": 0, "totalStars": 0,
        }
        for k, v in checks.items():
            if s.get(k) != v:
                diffs.append(f"L{n}.{k}: {s.get(k)!r} != {v!r}")
        require(not diffs, "level data mismatch: " + "; ".join(diffs[:6]))
        seen.append({"level": n, "cols": s["cols"], "rows": s["rows"], "par": s["par"], "cogs": s["cogTotal"], "crates": len(s["crates"])})
    return {"levels_checked": len(seen), "levels": seen}


def g02(ctx, g):
    got = build_g02(ctx)
    expected = g["G02"]
    for k in ("L1", "L2"):
        exp = expected[k]
        require(got[k]["path"] == exp["path"], f"{k} optimal path differs from golden: {got[k]['path']} vs {exp['path']}")
        require(got[k]["digest"] == exp["digest"], f"{k} final-state digest {got[k]['digest'][:16]} != golden {exp['digest'][:16]}")
        require(got[k]["moves"] == exp["moves"] and got[k]["stars"] == exp["stars"] == 3, f"{k} moves/stars wrong: {got[k]['moves']}/{got[k]['stars']}")
    return {"L1": {"moves": got["L1"]["moves"], "stars": got["L1"]["stars"], "digest": got["L1"]["digest"][:16]},
            "L2": {"moves": got["L2"]["moves"], "stars": got["L2"]["stars"], "digest": got["L2"]["digest"][:16]}}


def g03(ctx, g):
    got = build_g03(ctx)
    expected = g["G03"]
    for k in ("L3", "L4", "L5"):
        exp = expected[k]
        require(got[k]["path"] == exp["path"], f"{k} optimal path differs from golden")
        require(got[k]["digest"] == exp["digest"], f"{k} final-state digest {got[k]['digest'][:16]} != golden {exp['digest'][:16]}")
        require(got[k]["moves"] == exp["moves"] and got[k]["stars"] == exp["stars"] == 3, f"{k} moves/stars wrong: {got[k]['moves']}/{got[k]['stars']}")
    require(got["session_end"] == expected["session_end"] == {"state": "title", "clearedCount": 3, "totalStars": 9},
            f"after Enter on cleared level 5 the game must return to title: {got['session_end']} vs {expected['session_end']}")
    return {k: {"moves": got[k]["moves"], "stars": got[k]["stars"], "digest": got[k]["digest"][:16]} for k in ("L3", "L4", "L5")} | {"session_end": got["session_end"]}


CHECKS = [
    ("G01", "spec_level_data_matches_independent_copy", g01),
    ("G02", "golden_optimal_replay_L1_L2", g02),
    ("G03", "golden_optimal_replay_L3_L4_L5_full_session", g03),
]
