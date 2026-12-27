# -*- coding: utf-8 -*-
"""Baseline regression suite (B01-B16) for Gearworks.

These 16 tests describe what ALREADY works in task/initial and must keep working
after R1-R16 are implemented. They also run against solution/reference with
LV_TARGET pointing at it.
"""
import pytest

from conftest import png_diff, png_stats

HUD_IDS = ["hud-level", "hud-moves", "hud-par", "hud-cogs", "hud-hints", "hud-status"]


def test_b01_page_loads_title(game):
    game.open()
    st = game.state()
    assert st["version"] == "1.0"
    assert st["state"] == "title"
    assert st["level"] == 0
    size = game.page.evaluate("() => { const c = document.getElementById('game'); return [c.width, c.height]; }")
    assert size == [960, 540]
    assert "Gearworks" in game.page.text_content("#screen-title h1")
    assert game.page.text_content("#title-progress") == "CLEARED 0/5 · STARS 0"
    assert game.errors == []


def test_b02_enter_starts_level_1(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    st = game.state()
    assert st["state"] == "playing"
    assert st["level"] == 1
    assert st["moves"] == 0
    assert st["player"] == {"col": 2, "row": 2}
    assert game.page.eval_on_selector("#screen-title", "e => e.classList.contains('hidden')")


def test_b03_initial_hud_texts(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    texts = {i: game.page.text_content("#" + i) for i in HUD_IDS}
    assert texts == {
        "hud-level": "LEVEL 1/5", "hud-moves": "MOVES 0", "hud-par": "PAR 8",
        "hud-cogs": "COGS 0/1", "hud-hints": "HINTS 3", "hud-status": "READY",
    }
    assert game.page.text_content("#level-name") == "First Gear"


def test_b04_move_right_updates_state_and_hud(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.keyboard.press("ArrowRight")
    st = game.state()
    assert st["player"] == {"col": 3, "row": 2}
    assert st["moves"] == 1
    assert st["statusText"] == "MOVED"
    assert game.page.text_content("#hud-moves") == "MOVES 1"
    assert game.page.text_content("#hud-status") == "MOVED"


def test_b05_wasd_moves_on_floor(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    for code, col, row in [("KeyD", 3, 2), ("KeyS", 3, 3), ("KeyS", 3, 4), ("KeyW", 3, 3), ("KeyA", 2, 3)]:
        if code == "KeyA":
            break  # (2,3) holds the crate: pushing is a target feature, not baseline
        game.page.keyboard.press(code)
    st = game.state()
    assert st["player"] == {"col": 3, "row": 3}
    assert st["moves"] == 4


def test_b06_wall_blocks_left(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.keyboard.press("ArrowLeft")      # (1,2)
    game.page.keyboard.press("ArrowLeft")      # wall col 0 -> blocked
    st = game.state()
    assert st["player"] == {"col": 1, "row": 2}
    assert st["moves"] == 1
    assert st["statusText"] == "BLOCKED"
    assert game.page.text_content("#hud-status") == "BLOCKED"


def test_b07_wall_blocks_up(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.keyboard.press("ArrowUp")        # (2,1)
    game.page.keyboard.press("ArrowUp")        # wall row 0 -> blocked
    st = game.state()
    assert st["player"] == {"col": 2, "row": 1}
    assert st["moves"] == 1
    assert st["lastEvent"] == "blocked"


def test_b08_state_shape(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    st = game.state()
    for key in ("version", "state", "tick", "level", "levelName", "cols", "rows", "grid", "player", "crates",
                "cogsRemaining", "cogTotal", "cogGot", "gatesOpen", "moves", "par", "stars", "starsBest",
                "undoCount", "redoCount", "hintsLeft", "hintText", "statusText", "lastEvent", "cleared",
                "clearedCount", "totalStars", "progress"):
        assert key in st, key
    assert st["cols"] == 9 and st["rows"] == 6 and len(st["grid"]) == 6
    assert st["grid"][2] == "#.@.#.E.#"
    assert st["crates"] == [[2, 3]]
    assert st["cogsRemaining"] == [[5, 4]]
    assert st["cogTotal"] == 1 and st["par"] == 8
    assert isinstance(st["progress"], list) and len(st["progress"]) == 5


def test_b09_contract_clock(game):
    game.open()
    t0 = game.call("stepTicks", 0)      # switches to the manual clock deterministically
    assert game.call("isManualClock") is True
    assert game.call("stepTicks", 60) == t0 + 60
    assert game.state()["tick"] == t0 + 60
    assert game.call("resumeClock") is True
    assert game.call("isManualClock") is False
    assert game.call("stepTicks", 5) == t0 + 65


def test_b10_canvas_renders_and_changes_on_move(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.wait_for_timeout(120)
    shot_a = game.shot()
    sa = png_stats(shot_a)
    assert sa["lit_frac"] > 0.10
    assert sa["diff_bg_frac"] > 0.05
    assert sa["distinct_colors"] >= 8
    game.page.keyboard.press("ArrowRight")
    game.page.wait_for_timeout(120)
    shot_b = game.shot()
    assert png_diff(shot_a, shot_b) > 0.0008


def test_b11_dom_accessibility_attributes(game):
    game.open()
    hud = game.page.get_attribute("#hud", "aria-live")
    assert hud == "polite"
    assert game.page.get_attribute("#game", "role") == "img"
    assert (game.page.get_attribute("#game", "aria-label") or "").strip() != ""
    for bid in ["btn-start", "btn-levels", "btn-next", "btn-replay", "btn-close-levels",
                "lvl-btn-1", "lvl-btn-2", "lvl-btn-3", "lvl-btn-4", "lvl-btn-5"]:
        assert game.page.query_selector("#" + bid) is not None, bid


def test_b12_title_and_document_title(game):
    game.open()
    assert game.page.title().startswith("Gearworks")
    assert "Press Enter to start" in game.page.text_content("#screen-title")
    assert "Gearworks" in game.page.text_content("#level-name")


def test_b13_to_title_resets_hud(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.keyboard.press("ArrowRight")
    assert game.call("toTitle") == "title"
    st = game.state()
    assert st["state"] == "title" and st["level"] == 0 and st["player"] is None
    texts = {i: game.page.text_content("#" + i) for i in HUD_IDS}
    assert texts == {
        "hud-level": "LEVEL 0/5", "hud-moves": "MOVES 0", "hud-par": "PAR 0",
        "hud-cogs": "COGS 0/0", "hud-hints": "HINTS 0", "hud-status": "READY",
    }
    assert not game.page.eval_on_selector("#screen-title", "e => e.classList.contains('hidden')")


def test_b14_start_level_two_via_contract(game):
    game.open()
    game.call("stepTicks", 0)
    assert game.call("startLevel", 2) == "playing"
    st = game.state()
    assert st["level"] == 2 and st["levelName"] == "Conveyor"
    assert st["cols"] == 11 and st["rows"] == 7 and st["par"] == 11
    assert st["player"] == {"col": 2, "row": 2}
    assert st["crates"] == [[2, 3]] and st["cogsRemaining"] == [[3, 5]]
    assert game.page.text_content("#level-name") == "Conveyor"


def test_b15_unknown_keys_ignored(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    before = game.state()
    for code in ["KeyQ", "KeyP", "KeyT", "Digit9", "BracketLeft"]:
        game.page.keyboard.press(code)
    after = game.state()
    assert after["state"] == "playing"
    assert after["player"] == before["player"]
    assert after["moves"] == before["moves"]
    assert game.errors == []


def test_b16_enter_starts_level_one_again(game):
    game.open()
    game.call("stepTicks", 0)
    game.page.keyboard.press("Enter")
    game.page.keyboard.press("ArrowRight")
    game.call("toTitle")
    game.page.keyboard.press("Enter")
    st = game.state()
    assert st["state"] == "playing" and st["level"] == 1 and st["moves"] == 0
    assert st["player"] == {"col": 2, "row": 2}
