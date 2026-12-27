# -*- coding: utf-8 -*-
"""U01-U05: DOM screens, WebGL canvas pixels, accessibility, console cleanliness and texts."""
import gwmodel as GM
from common import require
from checks_goldens import replay_optimal

ALT_CODE = ["ArrowUp", "KeyW", "ArrowDown", "KeyS"]


def u01(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    require(pg.visible("#screen-title") and pg.hidden("#screen-cleared") and pg.hidden("#screen-levels"), "on load only the title overlay may be visible")
    pg.manual()
    pg.press("Enter")
    require(pg.hidden("#screen-title") and pg.hidden("#screen-cleared") and pg.hidden("#screen-levels"), "while playing no overlay may be visible")
    snap, st, problems = replay_optimal(pg, GM.get_level(1), GM.optimal_path(1), from_title=False)
    require(snap["state"] == "cleared", "precondition: L1 cleared")
    require(pg.visible("#screen-cleared") and pg.hidden("#screen-title") and pg.hidden("#screen-levels"), "cleared state must show only #screen-cleared")
    require(pg.text("#cleared-title") == "LEVEL 1 CLEARED" and pg.text("#cleared-stats") == "MOVES 8 · PAR 8 · STARS 3/3", f"cleared overlay texts: {pg.text('#cleared-title')!r} / {pg.text('#cleared-stats')!r}")
    pg.press("KeyL")
    require(pg.visible("#screen-levels") and pg.hidden("#screen-cleared") and pg.hidden("#screen-title"), "level select must show only #screen-levels")
    pg.click("#btn-close-levels")
    require(pg.visible("#screen-title") and pg.hidden("#screen-levels"), "#btn-close-levels must return to the title overlay")
    pg.click("#btn-start")
    require(pg.st()["state"] == "playing" and pg.hidden("#screen-title"), "#btn-start click must start playing and hide the title")
    return {"overlays": ["title", "none", "cleared", "levels", "title", "none"]}


def u02(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.start_level(1)
    shot_a = pg.shot(settle_ms=150)
    import pngmini
    im_a = pngmini.decode_png(shot_a)
    require(im_a["w"] == 960 and im_a["h"] == 540, f"canvas screenshot size must be 960x540, got {im_a['w']}x{im_a['h']}")
    sa = pngmini.stats(im_a, step=8, bg=(10, 14, 27))
    require(sa["lit_frac"] > 0.12, f"canvas looks blank: lit fraction {sa['lit_frac']:.3f}")
    require(sa["diff_bg_frac"] > 0.06, f"canvas mostly background: diff fraction {sa['diff_bg_frac']:.3f}")
    require(sa["distinct_colors"] >= 10, f"too few distinct colors for a 3D scene: {sa['distinct_colors']}")
    # move right -> pixels must change (player + sprite positions)
    pg.press("ArrowRight")
    shot_b = pg.shot(settle_ms=150)
    d1 = pngmini.diff(shot_a, shot_b)
    require(d1 > 0.0008, f"canvas did not repaint after the player moved (diff {d1:.5f})")
    # push the crate onto the plate -> crate + gate + plate colours change
    pg.start_level(1)
    shot_c = pg.shot(settle_ms=150)
    pg.press("ArrowDown")
    shot_d = pg.shot(settle_ms=150)
    d2 = pngmini.diff(shot_c, shot_d)
    require(d2 > 0.002, f"canvas did not repaint enough after pushing the crate/open the gate (diff {d2:.5f})")
    # level 5 (largest board, portals, conveyor) still renders a rich scene
    pg.start_level(5)
    s5 = pg.shot_stats(settle_ms=160)
    require(s5["lit_frac"] > 0.12 and s5["distinct_colors"] >= 10, f"level 5 render weak: {s5}")
    return {"L1": {"lit": round(sa["lit_frac"], 3), "colors": sa["distinct_colors"], "move_diff": round(d1, 5), "push_diff": round(d2, 5)},
            "L5": {"lit": round(s5["lit_frac"], 3), "colors": s5["distinct_colors"]}}


def u03(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    require(pg.attr("#game", "role") == "img", f"canvas role must be img: {pg.attr('#game', 'role')!r}")
    require(len((pg.attr("#game", "aria-label") or "").strip()) > 0, "canvas needs a non-empty aria-label")
    require(pg.attr("#hud", "aria-live") == "polite", f"#hud needs aria-live=polite: {pg.attr('#hud', 'aria-live')!r}")
    require(pg.attr("#level-name", "aria-live") == "polite", "#level-name needs aria-live=polite")
    for i in ("hud-level", "hud-moves", "hud-par", "hud-cogs", "hud-hints", "hud-status"):
        require(pg.page.query_selector("#" + i) is not None, f"missing HUD element #{i}")
    missing = pg.page.evaluate("""() => Array.from(document.querySelectorAll('button')).filter(b => {
        const txt = (b.getAttribute('aria-label') || b.textContent || '').trim();
        const vis = getComputedStyle(b).display !== 'none' && b.offsetParent !== null;
        return vis && !txt; }).map(b => b.id || b.outerHTML.slice(0, 50))""")
    require(not missing, f"visible buttons without accessible names: {missing}")
    return {"a11y": True}


def u04(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.press("KeyL"); pg.press("Escape")
    pg.press("Enter")
    for code in ("ArrowRight", "KeyS", "ArrowUp", "KeyA", "KeyZ", "KeyY", "KeyR", "KeyH", "KeyH"):
        pg.press(code)
    pg.call("toTitle"); pg.press("KeyL"); pg.click("#lvl-btn-3")
    pg.press("KeyH"); pg.press("KeyR"); pg.press("ArrowDown")
    pg.call("toTitle"); pg.press("KeyL"); pg.press("Escape")
    pg.reload(); pg.manual()
    pg.press("Enter")
    require(pg.errors() == [], f"console errors during UI flow: {pg.errors()[:4]}")
    require(pg.st()["state"] == "playing" and pg.st()["level"] == 1, f"should be playing level 1 after flow: {pg.st()['state']} L{pg.st()['level']}")
    return {"flow_len": 21, "errors": 0}


def u05(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    require("Gearworks" in pg.text("#screen-title h1"), "title heading must contain Gearworks")
    require("PlayCanvas" in pg.text("#screen-title .sub"), "subtitle must mention PlayCanvas")
    require(pg.text("#btn-start") == "开始游戏", f"#btn-start text: {pg.text('#btn-start')!r}")
    require(pg.text("#btn-levels") == "关卡选择 (L)", f"#btn-levels text: {pg.text('#btn-levels')!r}")
    require(pg.text("#btn-close-levels") == "返回标题 (Esc)", f"#btn-close-levels text: {pg.text('#btn-close-levels')!r}")
    require(pg.page.title().startswith("Gearworks"), f"document.title: {pg.page.title()!r}")
    for i in range(1, 6):
        require(pg.text(f"#lvl-btn-{i}") == f"LEVEL {i} · 0/3", f"level button {i} text: {pg.text(f'#lvl-btn-{i}')!r}")
    text = pg.text("#screen-title")
    require("方向键" in text and "WASD" in text and "H 提示" in text, "title controls text must list keys")
    pg.press("KeyL")
    require(pg.text("#screen-levels h2") == "Select Level", f"level screen heading: {pg.text('#screen-levels h2')!r}")
    return {"texts": True}


CHECKS = [
    ("U01", "overlays_title_cleared_levels_flow", u01),
    ("U02", "webgl_canvas_renders_3d_scene_and_repaints", u02),
    ("U03", "accessibility_roles_labels", u03),
    ("U04", "zero_console_errors_during_ui_flow", u04),
    ("U05", "static_texts_and_labels", u05),
]
