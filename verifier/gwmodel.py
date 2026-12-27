# -*- coding: utf-8 -*-
"""Gearworks independent rules model + BFS solver (used by verifier and by level design).

Grid legend:
  #  wall            .  floor            @  player start     G  crate (pushable)
  *  cog (collect)   E  exit             > < ^ v  conveyor    a b  portal pair
  1 2 3  pressure plates (colors 1..3)   A B C  gates (color 1..3; open iff all plates of that color hold a crate)
"""
from collections import deque

DIRS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
DIR_LIST = ['up', 'down', 'left', 'right']
CONV = {'>': (1, 0), '<': (-1, 0), '^': (0, -1), 'v': (0, 1)}
PLATE_CHARS = {'1': 0, '2': 1, '3': 2}
GATE_CHARS = {'A': 0, 'B': 1, 'C': 2}
NCOLORS = 3


class Level:
    def __init__(self, num, name, rows, hints, par=None):
        self.num = num
        self.name = name
        self.rows = rows
        self.hints = hints
        self.par = par
        self.rows_n = len(rows)
        self.cols_n = max(len(r) for r in rows)
        assert all(len(r) == self.cols_n for r in rows), f"level {num} rows not rectangular"
        self.walls = set()
        self.plates = []      # (col,row,color)
        self.gates = {}       # (col,row) -> color
        self.conveyors = {}   # (col,row) -> (dx,dy)
        self.portals = {}     # 'a'/'b' -> (col,row)
        self.cogs = []        # [(col,row)]
        self.crates0 = []     # [(col,row)]
        self.start = None
        self.exit = None
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                p = (c, r)
                if ch == '#': self.walls.add(p)
                elif ch == '@': self.start = p
                elif ch == 'G': self.crates0.append(p)
                elif ch == '*': self.cogs.append(p)
                elif ch == 'E': self.exit = p
                elif ch in CONV: self.conveyors[p] = CONV[ch]
                elif ch in PLATE_CHARS: self.plates.append((c, r, PLATE_CHARS[ch]))
                elif ch in GATE_CHARS: self.gates[p] = GATE_CHARS[ch]
                elif ch in ('a', 'b'): self.portals[ch] = p
                elif ch == '.': pass
                else: raise ValueError(f"bad char {ch!r} in level {num} at {p}")
        assert self.start and self.exit, f"level {num} needs @ and E"
        self.crates0 = sorted(self.crates0)
        self.cogs = sorted(self.cogs)
        self.plates_by_color = {i: [(c, r) for (c, r, col) in self.plates if col == i] for i in range(NCOLORS)}

    def in_bounds(self, p):
        return 0 <= p[0] < self.cols_n and 0 <= p[1] < self.rows_n

    def gates_open(self, crates):
        cr = set(crates)
        out = []
        for col in range(NCOLORS):
            pls = self.plates_by_color[col]
            out.append(all(p in cr for p in pls) if pls else (not any(c == col for c in self.gates.values())))
        return out

    def gate_closed_at(self, p, crates):
        if p in self.gates:
            return not self.gates_open(crates)[self.gates[p]]
        return False


class State:
    __slots__ = ('player', 'crates', 'cogs', 'moves', 'history', 'redo', 'hints_left', 'hint_text', 'status', 'cleared', 'last_event')

    def __init__(self, player, crates, cogs, moves=0, history=None, redo=None, hints_left=3, hint_text='', status='READY', cleared=False, last_event='start'):
        self.player = player
        self.crates = tuple(sorted(crates))
        self.cogs = tuple(sorted(cogs))     # remaining (uncollected) cogs
        self.moves = moves
        self.history = history if history is not None else []
        self.redo = redo if redo is not None else []
        self.hints_left = hints_left
        self.hint_text = hint_text
        self.status = status
        self.cleared = cleared
        self.last_event = last_event

    def key(self):
        return (self.player, self.crates, self.cogs)

    def snap(self):
        return (self.player, self.crates, self.cogs, self.moves)

    def clone(self):
        return State(self.player, self.crates, self.cogs, self.moves, list(self.history), list(self.redo), self.hints_left, self.hint_text, self.status, self.cleared, self.last_event)


def fresh(lv):
    return State(lv.start, lv.crates0, lv.cogs)


def stars_for(lv, moves):
    if moves <= lv.par: return 3
    if moves <= lv.par + 4: return 2
    return 1


def resolve_move(lv, st, d):
    """Apply one move in direction d. Returns (new_state, event)
    event in ('move','push','blocked','cleared','need_cogs')."""
    if st.cleared:
        return st, 'blocked'
    dx, dy = DIRS[d]
    p = st.player
    t = (p[0] + dx, p[1] + dy)
    st2 = st.clone()
    crates = list(st.crates)
    crset = set(crates)

    def blocked():
        st2.status = 'BLOCKED'
        st2.last_event = 'blocked'
        return st2, 'blocked'

    if not lv.in_bounds(t) or t in lv.walls:
        return blocked()
    if lv.gate_closed_at(t, crates):
        return blocked()
    event = 'move'
    if t in crset:
        t2 = (t[0] + dx, t[1] + dy)
        if not lv.in_bounds(t2) or t2 in lv.walls: return blocked()
        if t2 in crset: return blocked()
        if lv.gate_closed_at(t2, crates): return blocked()
        if t2 == lv.exit or t2 in lv.portals.values(): return blocked()
        if t2 in lv.gates: return blocked()       # crates may never rest on gate cells
        crates.remove(t); crates.append(t2); crates.sort()
        crset = set(crates)
        event = 'push'
    p = t
    if lv.gate_closed_at(p, crates):
        return blocked()
    remaining = list(st2.cogs)

    def collect(pos):
        if pos in remaining:
            remaining.remove(pos)

    collect(p)
    if p in lv.conveyors:
        cdx, cdy = lv.conveyors[p]
        t3 = (p[0] + cdx, p[1] + cdy)
        if lv.in_bounds(t3) and t3 not in lv.walls and t3 not in crset and not lv.gate_closed_at(t3, crates):
            p = t3
            collect(p)
    if p in lv.portals.values():
        for k, pos in lv.portals.items():
            if pos == p:
                p = lv.portals['b' if k == 'a' else 'a']
                break
        collect(p)
    if lv.gate_closed_at(p, crates):
        return blocked()
    st2.player = p
    st2.crates = tuple(crates)
    st2.cogs = tuple(sorted(remaining))
    st2.moves = st.moves + 1
    st2.history = list(st.history) + [st.snap()]
    st2.redo = []
    st2.hint_text = st.hint_text
    st2.hints_left = st.hints_left
    if p == lv.exit and len(remaining) == 0:
        st2.cleared = True
        st2.status = 'CLEARED'
        st2.last_event = 'cleared'
        return st2, 'cleared'
    if p == lv.exit:
        st2.status = 'NEED COGS'
        st2.last_event = 'need_cogs'
        return st2, 'need_cogs'
    st2.status = 'PUSHED' if event == 'push' else 'MOVED'
    st2.last_event = event
    return st2, event


def undo(lv, st):
    if st.cleared or not st.history:
        return st.clone()
    s2 = st.clone()
    prev = s2.history.pop()
    s2.redo.append(s2.snap())
    s2.player, s2.crates, s2.cogs, s2.moves = prev
    s2.status = 'UNDONE'; s2.last_event = 'undo'
    return s2


def redo(lv, st):
    if st.cleared or not st.redo:
        return st.clone()
    s2 = st.clone()
    nxt = s2.redo.pop()
    s2.history.append(s2.snap())
    s2.player, s2.crates, s2.cogs, s2.moves = nxt
    s2.status = 'REDONE'; s2.last_event = 'redo'
    return s2


def reset_level(lv, st):
    s2 = fresh(lv)
    s2.hints_left = 3; s2.hint_text = ''; s2.status = 'READY'; s2.last_event = 'reset'
    return s2


def use_hint(lv, st):
    s2 = st.clone()
    if s2.cleared:
        return s2
    if s2.hints_left <= 0:
        s2.status = 'NO HINTS LEFT'; s2.last_event = 'hint_empty'
        return s2
    s2.hints_left -= 1
    idx = 2 - s2.hints_left
    s2.hint_text = lv.hints[idx]
    s2.status = 'HINT: ' + s2.hint_text
    s2.last_event = 'hint'
    return s2


def bfs(lv, max_states=400000):
    start = fresh(lv)
    k0 = start.key()
    dist = {k0: 0}
    prev = {k0: None}
    q = deque([start])
    best_end = None
    while q:
        st = q.popleft()
        d0 = dist[st.key()]
        if d0 > 80:
            continue
        for d in DIR_LIST:
            ns, ev = resolve_move(lv, st, d)
            if ev == 'blocked':
                continue
            k = ns.key()
            if k in dist:
                continue
            dist[k] = d0 + 1
            prev[k] = (st.key(), d)
            if ns.cleared:
                best_end = k
                break
            if len(dist) > max_states:
                raise RuntimeError('BFS state explosion')
            q.append(ns)
        if best_end:
            break
    if not best_end:
        return None
    path = []
    k = best_end
    while prev[k] is not None:
        pk, d = prev[k]
        path.append(d)
        k = pk
    path.reverse()
    return path


def replay(lv, moves):
    st = fresh(lv)
    states = []
    for d in moves:
        st, ev = resolve_move(lv, st, d)
        assert ev != 'blocked', f"level {lv.num}: solution move blocked at {d}"
        states.append(st)
    assert st.cleared, f"level {lv.num}: solution does not clear"
    return st, states


# ---------------------------------------------------------------------------------------------
# Spec copy of the five levels (independent restatement used by the verifier; must match the
# game's observable level data — G01 checks that, BFS builds optimal solutions from this copy).
# ---------------------------------------------------------------------------------------------
LEVELS_DATA = [
    {"id": 1, "name": "First Gear", "par": 8,
     "rows": ["#########", "#...#...#", "#.@.#.E.#", "#.G.A...#", "#.1.#*..#", "#########"],
     "hints": ["把齿轮箱推到数字踏板上，闸门就会打开。", "收集全部小齿轮后才能从出口离开。", "按 Z 可以撤销，按 R 重来。"]},
    {"id": 2, "name": "Conveyor", "par": 11,
     "rows": ["###########", "#.....#...#", "#.@...A>E.#", "#.G...#...#", "#.1...#...#", "#..*..#...#", "###########"],
     "hints": ["踏板需要齿轮箱压住，推动它之前先想好退路。", "传送带会把你向箭头方向多送一格。", "先拿小齿轮，再走出口。"]},
    {"id": 3, "name": "Twin Colors", "par": 26,
     "rows": ["###########", "#..*...#.E#", "#.@..G.#..#", "#......#B##", "#.G..2.#A##", "#..1.*...##", "###########"],
     "hints": ["同色踏板全部压住，同色闸门才会打开。", "两个箱子分别对应 1 号与 2 号踏板（1→A，2→B）。", "先想好站位：箱子推进死角就按 Z 撤销。"]},
    {"id": 4, "name": "Portal Loop", "par": 27,
     "rows": ["############", "#....*###.E#", "#.@...###A##", "#..G..###B##", "#.1.2.##>.##", "#...G.##.*##", "#a....#b..##", "############"],
     "hints": ["箱子不能穿过传送门，只有你能。", "先压好左侧两个踏板打开 A、B 闸门。", "踩上左侧的 a 会出现在右侧的 b；右侧传送带会把你送进竖井。"]},
    {"id": 5, "name": "Clocktower Core", "par": 26,
     "rows": ["#############", "#...#..##E###", "#.@.#.*##A###", "#..G...##B###", "#.##.2.#...##", "#.1.G..#>.*##", "#a...#.#b.###", "#############"],
     "hints": ["左侧两个箱子要分别压住 1 号与 2 号踏板。", "右侧竖井：从传送门 b 出来向上踩传送带，再穿过 B、A 两道闸门。", "别忘了右上角与右侧的小齿轮，全部收集后出口才会开启。"]},
]


def load_levels():
    return [Level(d["id"], d["name"], d["rows"], d["hints"], par=d["par"]) for d in LEVELS_DATA]


_SOL_CACHE = {}


def optimal_path(level_num, max_states=400000):
    """BFS-optimal move list for level `level_num` (1..5) under the independent rules model."""
    if level_num not in _SOL_CACHE:
        lv = next(l for l in load_levels() if l.num == level_num)
        path = bfs(lv, max_states=max_states)
        if path is None:
            raise RuntimeError(f"level {level_num} has no solution under the spec model")
        _SOL_CACHE[level_num] = path
    return list(_SOL_CACHE[level_num])


def get_level(level_num):
    return next(l for l in load_levels() if l.num == level_num)
