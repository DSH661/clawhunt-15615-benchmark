# -*- coding: utf-8 -*-
"""P01-P03: performance budgets (tick counter, rAF pacing with PlayCanvas/WebGL, snapshot & level-load cost)."""
from common import require

TICKS_2000_BUDGET_MS = 800.0
RAF_MEDIAN_BUDGET_MS = 45.0     # headless SwiftShader WebGL: measured ~20-25 ms median
RAF_P95_BUDGET_MS = 90.0
RAF_MAX_BUDGET_MS = 300.0
SNAPSHOT_1000_BUDGET_MS = 400.0
START_LEVEL_AVG_BUDGET_MS = 900.0


def p01(ctx, g):
    pg, _ = ctx.new_page()
    pg.open("?manual=1")
    ms = pg.page.evaluate("""() => { const G = window.Gearworks; const t0 = performance.now(); G.stepTicks(2000); const t1 = performance.now(); return +(t1 - t0).toFixed(3); }""")
    require(ms <= TICKS_2000_BUDGET_MS, f"stepTicks(2000) too slow: {ms} ms (budget {TICKS_2000_BUDGET_MS})")
    require(pg.st()["tick"] >= 2000, "tick counter must have advanced by 2000")
    return {"ticks_2000_ms": ms, "budget_ms": TICKS_2000_BUDGET_MS}


def p02(ctx, g):
    pg, _ = ctx.new_page()
    pg.open()
    pg.manual()
    pg.start_level(5)
    pg.call("resumeClock")   # real-time loop with the PlayCanvas board animating every frame
    pg.page.wait_for_timeout(200)
    raf = pg.page.evaluate("""() => new Promise(res => { const ts = []; let last = performance.now();
        function f(now) { ts.push(now - last); last = now;
          if (ts.length < 120) requestAnimationFrame(f);
          else { const s = ts.slice().sort((a, b) => a - b);
            res({ median: +s[60].toFixed(3), p95: +s[Math.floor(s.length * 0.95)].toFixed(3), max: +s[s.length - 1].toFixed(3), n: ts.length }); } }
        requestAnimationFrame(f); })""")
    require(raf["n"] == 120, f"expected 120 rAF samples, got {raf['n']}")
    require(raf["median"] <= RAF_MEDIAN_BUDGET_MS, f"rAF median {raf['median']} ms > {RAF_MEDIAN_BUDGET_MS} ms on level 5")
    require(raf["p95"] <= RAF_P95_BUDGET_MS, f"rAF p95 {raf['p95']} ms > {RAF_P95_BUDGET_MS} ms")
    require(raf["max"] <= RAF_MAX_BUDGET_MS, f"rAF max {raf['max']} ms > {RAF_MAX_BUDGET_MS} ms (long frame)")
    s = pg.st()
    require(s["state"] == "playing" and s["tick"] > 0, "real-time clock must keep ticking")
    return {"raf_median_ms": raf["median"], "raf_p95_ms": raf["p95"], "raf_max_ms": raf["max"], "tick_after": s["tick"]}


def p03(ctx, g):
    pg, _ = ctx.new_page()
    pg.open("?manual=1")
    res = pg.page.evaluate("""() => { const G = window.Gearworks; G.startLevel(5);
        const t0 = performance.now(); let acc = 0; for (let i = 0; i < 1000; i++) acc += G.getState().moves; const t1 = performance.now();
        const t2 = performance.now(); for (let i = 0; i < 6; i++) { G.startLevel(1); G.startLevel(5); } const t3 = performance.now();
        return { snapshot_1000: +(t1 - t0).toFixed(3), start_cycle_avg: +((t3 - t2) / 12).toFixed(3) }; }""")
    require(res["snapshot_1000"] <= SNAPSHOT_1000_BUDGET_MS, f"1000 snapshots took {res['snapshot_1000']} ms (budget {SNAPSHOT_1000_BUDGET_MS})")
    require(res["start_cycle_avg"] <= START_LEVEL_AVG_BUDGET_MS, f"startLevel incl. PlayCanvas board rebuild averaged {res['start_cycle_avg']} ms (budget {START_LEVEL_AVG_BUDGET_MS})")
    return {"snapshot_1000_ms": res["snapshot_1000"], "start_level_avg_ms": res["start_cycle_avg"], "budgets_ms": {"snapshot_1000": SNAPSHOT_1000_BUDGET_MS, "start_level_avg": START_LEVEL_AVG_BUDGET_MS}}


CHECKS = [
    ("P01", "step_ticks_2000_within_budget", p01),
    ("P02", "raf_pacing_level5_playcanvas_within_budget", p02),
    ("P03", "snapshot_and_level_rebuild_cost", p03),
]
