# -*- coding: utf-8 -*-
"""REG01-REG08: independent regression checks for the 16 baseline behaviours of task/initial."""
from common import require
import pngmini


def reg01(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    s = pg.st()
    require(s["version"] == "1.0" and s["state"] == "title" and s["level"] == 0, f"fresh load must be on title: {s['state']} v{s['version']}")
    size = pg.page.evaluate("() => { const c = document.getElementById('game'); return [c.width, c.height]; }")
    require(size == [960, 540], f"canvas backing size must stay 960x540: {size}")
    require("Gearworks" in pg.text("#screen-title h1") and pg.page.title().startswith("Gearworks"), "title text wrong")
    require(pg.errors() == [], f"console errors on load: {pg.errors()[:3]}")
    return {"load": True}


def reg02(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("Enter")
    s = pg.st()
    require(s["state"] == "playing" and s["level"] == 1 and s["moves"] == 0 and s["player"] == {"col": 2, "row": 2}, f"Enter must start level 1 at (2,2): {s['state']} {s['level']} {s['player']}")
    require(pg.hidden("#screen-title"), "title overlay must hide when playing")
    return {"enter_start": True}


def reg03(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("Enter")
    pg.press("ArrowRight"); pg.press("KeyS")
    s = pg.st()
    require(s["player"] == {"col": 3, "row": 3} and s["moves"] == 2 and s["statusText"] == "MOVED", f"movement wrong: {s['player']} moves={s['moves']} {s['statusText']}")
    exp = {"hud-level": "LEVEL 1/5", "hud-moves": "MOVES 2", "hud-par": "PAR 8", "hud-cogs": "COGS 0/1", "hud-hints": "HINTS 3", "hud-status": "MOVED"}
    got = {i: pg.text("#" + i) for i in exp}
    require(got == exp, f"HUD texts wrong: {got}")
    require(pg.text("#level-name") == "First Gear", "level name wrong")
    return {"hud": exp}


def reg04(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("Enter")
    pg.press("ArrowLeft"); pg.press("ArrowLeft")
    s = pg.st()
    require(s["player"] == {"col": 1, "row": 2} and s["moves"] == 1 and s["statusText"] == "BLOCKED", f"wall block left wrong: {s['player']} moves={s['moves']} {s['statusText']}")
    pg.press("ArrowUp"); pg.press("ArrowUp")
    s = pg.st()
    require(s["player"] == {"col": 1, "row": 1} and s["moves"] == 2 and s["lastEvent"] == "blocked", f"wall block up wrong: {s['player']} moves={s['moves']} {s['lastEvent']}")
    return {"blocks": True}


def reg05(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("Enter")
    s = pg.st()
    for key in ("version", "state", "tick", "level", "levelName", "cols", "rows", "grid", "player", "crates",
                "cogsRemaining", "cogTotal", "cogGot", "gatesOpen", "moves", "par", "stars", "starsBest",
                "undoCount", "redoCount", "hintsLeft", "hintText", "statusText", "lastEvent", "cleared",
                "clearedCount", "totalStars", "progress"):
        require(key in s, f"snapshot missing key {key}")
    require(s["cols"] == 9 and s["rows"] == 6 and len(s["grid"]) == 6 and s["grid"][2] == "#.@.#.E.#", "L1 grid wrong")
    require(s["crates"] == [[2, 3]] and s["cogsRemaining"] == [[5, 4]] and s["cogTotal"] == 1 and s["par"] == 8, "L1 data wrong")
    require(isinstance(s["progress"], list) and len(s["progress"]) == 5 and len(s["gatesOpen"]) == 3, "progress/gatesOpen shape wrong")
    return {"shape": True}


def reg06(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    t0 = pg.call("stepTicks", 0)          # switches to the manual clock deterministically
    require(pg.call("isManualClock") is True, "stepTicks must switch to the manual clock")
    require(pg.call("stepTicks", 60) == t0 + 60, f"stepTicks(60) must add 60: {t0} -> {pg.call('stepTicks', 0)} expected {t0 + 60}")
    require(pg.st()["tick"] == t0 + 60, "tick must equal base + 60 on the manual clock")
    require(pg.call("resumeClock") is True and pg.call("isManualClock") is False, "resumeClock must end manual clock")
    require(pg.call("stepTicks", 5) == t0 + 65, "stepTicks(5) must add 5")
    return {"clock": True}


def reg07(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    box = pg.page.eval_on_selector("#game", "e => { const r = e.getBoundingClientRect(); return [r.width, r.height]; }")
    require(abs((box[0] / box[1]) - (960 / 540)) < 0.02 and box[0] <= 1280, f"canvas CSS aspect ratio wrong: {box}")
    pg.press("Enter")
    shot_a = pg.shot(settle_ms=150)
    sa = pngmini.stats(pngmini.decode_png(shot_a), step=8, bg=(10, 14, 27))
    require(sa["lit_frac"] > 0.10 and sa["distinct_colors"] >= 8, f"canvas not rendering a scene: {sa}")
    pg.press("ArrowRight")
    shot_b = pg.shot(settle_ms=150)
    require(pngmini.diff(shot_a, shot_b) > 0.0008, "canvas must repaint after moving")
    pg.page.set_viewport_size({"width": 700, "height": 640})
    box2 = pg.page.eval_on_selector("#game", "e => { const r = e.getBoundingClientRect(); return [r.width, r.height]; }")
    require(box2[0] <= 700 and abs((box2[0] / box2[1]) - (960 / 540)) < 0.03, f"canvas must scale responsively: {box2}")
    return {"box": box, "narrow": box2, "colors": sa["distinct_colors"]}


def reg08(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("Enter")
    before = pg.st()
    for code in ("KeyQ", "KeyP", "KeyT", "Digit9", "BracketLeft"):
        pg.press(code)
    after = pg.st()
    require(after["state"] == "playing" and after["player"] == before["player"] and after["moves"] == before["moves"], "unknown keys must be ignored")
    require(pg.errors() == [], f"unknown keys raised console errors: {pg.errors()[:2]}")
    require(pg.call("toTitle") == "title", "toTitle must return to title")
    s = pg.st()
    exp = {"hud-level": "LEVEL 0/5", "hud-moves": "MOVES 0", "hud-par": "PAR 0", "hud-cogs": "COGS 0/0", "hud-hints": "HINTS 0", "hud-status": "READY"}
    got = {i: pg.text("#" + i) for i in exp}
    require(s["level"] == 0 and s["player"] is None and got == exp, f"title HUD after toTitle wrong: {got}")
    require(pg.call("startLevel", 2) == "playing", "startLevel(2) must start level 2")
    s = pg.st()
    require(s["level"] == 2 and s["levelName"] == "Conveyor" and s["cols"] == 11 and s["rows"] == 7 and s["par"] == 11 and s["player"] == {"col": 2, "row": 2}, f"level 2 data wrong: {s['level']} {s['levelName']} {s['cols']}x{s['rows']} par={s['par']}")
    require(s["crates"] == [[2, 3]] and s["cogsRemaining"] == [[3, 5]], "level 2 entities wrong")
    return {"ignored": True, "level2": True}


CHECKS = [
    ("REG01", "baseline_title_load_canvas", reg01),
    ("REG02", "baseline_enter_starts_level1", reg02),
    ("REG03", "baseline_movement_and_hud", reg03),
    ("REG04", "baseline_wall_blocks", reg04),
    ("REG05", "baseline_state_shape_and_level1_data", reg05),
    ("REG06", "baseline_contract_clock", reg06),
    ("REG07", "baseline_canvas_renders_scales", reg07),
    ("REG08", "baseline_unknown_keys_toTitle_startLevel2", reg08),
]
