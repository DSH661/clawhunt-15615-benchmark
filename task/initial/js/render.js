// render.js — Gearworks PlayCanvas 3D renderer (WebGL, PlayCanvas 2.x vendored in vendor/).
// Stateless with respect to game rules: sync(snapshot) draws whatever the simulation reports.

export function createRenderer(canvas) {
  const app = new pc.Application(canvas, {
    graphicsDeviceOptions: { preserveDrawingBuffer: true, antialias: true, alpha: false },
  });
  app.setCanvasFillMode(pc.FILLMODE_NONE);
  app.setCanvasResolution(pc.RESOLUTION_FIXED, 960, 540);

  const cam = new pc.Entity('camera');
  cam.addComponent('camera', { clearColor: new pc.Color(0.04, 0.055, 0.105), far: 200, near: 0.1, fov: 40 });
  app.root.addChild(cam);

  const sun = new pc.Entity('sun');
  sun.addComponent('light', { type: 'directional', intensity: 1.05, color: new pc.Color(1.0, 0.96, 0.9) });
  sun.setEulerAngles(50, 35, 0);
  app.root.addChild(sun);

  const fill = new pc.Entity('fill');
  fill.addComponent('light', { type: 'directional', intensity: 0.35, color: new pc.Color(0.45, 0.55, 1.0) });
  fill.setEulerAngles(60, -140, 0);
  app.root.addChild(fill);

  const mats = {};
  function mat(name, r, g, b, emissive = 0.0, gloss = 0.35) {
    if (mats[name]) return mats[name];
    const m = new pc.StandardMaterial();
    m.diffuse = new pc.Color(r, g, b);
    m.gloss = gloss;
    if (emissive > 0) m.emissive = new pc.Color(r * emissive, g * emissive, b * emissive);
    m.update();
    mats[name] = m;
    return m;
  }

  const COLORS = {
    slab: [0.085, 0.105, 0.20],
    wall: [0.24, 0.21, 0.36],
    crate: [0.86, 0.54, 0.22],
    cog: [1.0, 0.82, 0.28],
    player: [0.25, 0.85, 0.92],
    hat: [0.95, 0.95, 0.90],
    exit: [1.0, 0.85, 0.35],
    conv: [0.95, 0.62, 0.22],
    portalA: [0.72, 0.42, 1.0],
    portalB: [0.30, 0.90, 0.80],
    gate: [[0.92, 0.30, 0.32], [0.28, 0.82, 0.44], [0.32, 0.52, 1.0]],
    plate: [[0.95, 0.38, 0.40], [0.32, 0.86, 0.48], [0.38, 0.58, 1.0]],
  };
  const M = {
    slab: mat('slab', ...COLORS.slab, 0.0, 0.15),
    wall: mat('wall', ...COLORS.wall, 0.0, 0.25),
    crate: mat('crate', ...COLORS.crate, 0.05, 0.45),
    crateTop: mat('crateTop', 0.55, 0.33, 0.12, 0.0, 0.3),
    cog: mat('cog', ...COLORS.cog, 0.45, 0.6),
    player: mat('player', ...COLORS.player, 0.15, 0.5),
    hat: mat('hat', ...COLORS.hat, 0.1, 0.4),
    exit: mat('exit', ...COLORS.exit, 0.45, 0.5),
    exitLocked: mat('exitLocked', 0.45, 0.38, 0.22, 0.05, 0.3),
    conv: mat('conv', ...COLORS.conv, 0.35, 0.5),
    portalA: mat('portalA', ...COLORS.portalA, 0.55, 0.5),
    portalB: mat('portalB', ...COLORS.portalB, 0.55, 0.5),
  };
  for (let i = 0; i < 3; i++) {
    M['gate' + i] = mat('gate' + i, ...COLORS.gate[i], 0.12, 0.45);
    M['gateOpen' + i] = mat('gateOpen' + i, COLORS.gate[i][0] * 0.35, COLORS.gate[i][1] * 0.35, COLORS.gate[i][2] * 0.35, 0.0, 0.2);
    M['plate' + i] = mat('plate' + i, ...COLORS.plate[i], 0.18, 0.5);
    M['plateOn' + i] = mat('plateOn' + i, ...COLORS.plate[i], 0.85, 0.6);
  }

  function makeEntity(type, m, parent) {
    const e = new pc.Entity();
    e.addComponent('render', { type, material: m, castShadows: false, receiveShadows: false });
    if (parent) parent.addChild(e);
    return e;
  }

  let boardRoot = null;
  let curKey = '';
  let refs = null;

  function wx(c, cols) { return c - (cols - 1) / 2; }
  function wz(r, rows) { return r - (rows - 1) / 2; }

  function destroyBoard() {
    if (boardRoot) { boardRoot.destroy(); boardRoot = null; }
    refs = null;
    curKey = '';
  }

  function buildBoard(s) {
    destroyBoard();
    boardRoot = new pc.Entity('board');
    app.root.addChild(boardRoot);
    const cols = s.cols, rows = s.rows;
    refs = { cols, rows, gates: [], plates: [], crates: [], cogs: [], player: null, exit: null, cogTotal: s.cogTotal, rate: 200 };

    // slab
    const slab = makeEntity('box', M.slab, boardRoot);
    slab.setLocalScale(cols + 0.6, 0.2, rows + 0.6);
    slab.setPosition(0, -0.13, 0);

    // camera framing
    const dist = Math.max(cols * 0.98, rows * 1.42) + 4.2;
    cam.setPosition(0, dist * 0.74, dist * 0.72);
    cam.lookAt(0, 0.1, rows * 0.03);

    const plateAt = new Map();
    for (const tier of ['plateAt']) void tier;
    for (let r = 0; r < rows; r++) {
      const line = s.grid[r];
      for (let c = 0; c < cols; c++) {
        const ch = line[c];
        const x = wx(c, cols), z = wz(r, rows);
        if (ch === '#') {
          const w = makeEntity('box', M.wall, boardRoot);
          w.setLocalScale(0.96, 0.9, 0.96);
          w.setPosition(x, 0.42, z);
        } else if (ch === '>' || ch === '<' || ch === '^' || ch === 'v') {
          const a = makeEntity('box', M.conv, boardRoot);
          a.setLocalScale(0.58, 0.05, 0.2);
          a.setPosition(x, 0.02, z);
          a.setEulerAngles(0, ch === '>' ? 0 : ch === '<' ? 180 : ch === 'v' ? 90 : -90, 0);
        } else if (ch === '1' || ch === '2' || ch === '3') {
          const ci = Number(ch) - 1;
          const p = makeEntity('cylinder', M['plate' + ci], boardRoot);
          p.setLocalScale(0.72, 0.09, 0.72);
          p.setPosition(x, 0.06, z);
          refs.plates.push({ entity: p, color: ci, c, r });
        } else if (ch === 'A' || ch === 'B' || ch === 'C') {
          const ci = ch.charCodeAt(0) - 65;
          const g = makeEntity('box', M['gate' + ci], boardRoot);
          g.setLocalScale(0.88, 0.92, 0.88);
          g.setPosition(x, 0.46, z);
          refs.gates.push({ entity: g, color: ci, c, r });
        } else if (ch === 'a' || ch === 'b') {
          const po = makeEntity('cylinder', ch === 'a' ? M.portalA : M.portalB, boardRoot);
          po.setLocalScale(0.62, 0.12, 0.62);
          po.setPosition(x, 0.08, z);
        } else if (ch === 'E') {
          const ex = makeEntity('cylinder', M.exit, boardRoot);
          ex.setLocalScale(0.76, 0.12, 0.76);
          ex.setPosition(x, 0.08, z);
          refs.exit = ex;
        }
      }
    }
    // crates
    for (let i = 0; i < s.crates.length; i++) {
      const ce = new pc.Entity('crate');
      boardRoot.addChild(ce);
      const body = makeEntity('box', M.crate, ce);
      body.setLocalScale(0.8, 0.72, 0.8);
      body.setLocalPosition(0, 0.36, 0);
      const cap = makeEntity('box', M.crateTop, ce);
      cap.setLocalScale(0.84, 0.12, 0.84);
      cap.setLocalPosition(0, 0.76, 0);
      refs.crates.push(ce);
    }
    // cogs
    for (let i = 0; i < s.cogTotal + 2; i++) {
      const cg = makeEntity('cylinder', M.cog, boardRoot);
      cg.setLocalScale(0.5, 0.16, 0.5);
      cg.enabled = false;
      refs.cogs.push(cg);
    }
    // player
    const pe = new pc.Entity('player');
    boardRoot.addChild(pe);
    const body = makeEntity('cylinder', M.player, pe);
    body.setLocalScale(0.58, 0.6, 0.58);
    body.setLocalPosition(0, 0.42, 0);
    const head = makeEntity('sphere', M.hat, pe);
    head.setLocalScale(0.36, 0.36, 0.36);
    head.setLocalPosition(0, 0.86, 0);
    refs.player = pe;
  }

  function sync(s) {
    const active = (s.state === 'playing' || s.state === 'cleared') && s.grid && s.grid.length > 0;
    if (!active) {
      if (boardRoot) destroyBoard();
      return;
    }
    const k = `${s.level}:${s.cols}x${s.rows}:${s.grid.join('|')}`;
    if (k !== curKey) { buildBoard(s); curKey = k; }
    const cols = refs.cols, rows = refs.rows;
    refs.cols = cols; refs.rows = rows;
    // player
    refs.player.setPosition(wx(s.player.col, cols), Math.sin(s.tick * 0.16) * 0.03, wz(s.player.row, rows));
    // crates (pool may grow if fewer at start; rebuild handles counts at level start)
    for (let i = 0; i < refs.crates.length; i++) {
      const ce = refs.crates[i];
      if (i < s.crates.length) {
        ce.enabled = true;
        ce.setPosition(wx(s.crates[i][0], cols), 0, wz(s.crates[i][1], rows));
      } else {
        ce.enabled = false;
      }
    }
    // cogs remaining
    const rem = new Set(s.cogsRemaining.map((p) => p[0] + ',' + p[1]));
    let ci = 0;
    for (let r = 0; r < rows; r++) {
      const line = s.grid[r];
      for (let c = 0; c < cols; c++) {
        if (line[c] === '*' && ci < refs.cogs.length) {
          const cg = refs.cogs[ci++];
          cg.enabled = rem.has(c + ',' + c);
          cg.setPosition(wx(c, cols), 0.42 + Math.sin(s.tick * 0.12 + c) * 0.05, wz(r, rows));
          cg.setEulerAngles(0, s.tick * 2.2, 0);
        }
      }
    }
    // gates & plates
    const crateSet = new Set(s.crates.map((p) => p[0] + ',' + p[1]));
    for (const g of refs.gates) {
      const open = !!s.gatesOpen[g.color];
      const mi = g.entity.render.meshInstances[0];
      mi.material = open ? M['gateOpen' + g.color] : M['gate' + g.color];
      g.entity.setLocalScale(0.88, open ? 0.14 : 0.92, 0.88);
      g.entity.setPosition(wx(g.c, cols), open ? 0.07 : 0.46, wz(g.r, rows));
    }
    for (const p of refs.plates) {
      const on = crateSet.has(p.c + ',' + p.r);
      const mi = p.entity.render.meshInstances[0];
      mi.material = on ? M['plateOn' + p.color] : M['plate' + p.color];
      p.entity.setPosition(wx(p.c, cols), on ? 0.05 : 0.075, wz(p.r, rows));
    }
    if (refs.exit) {
      const unlocked = s.cogGot >= s.cogTotal;
      refs.exit.render.meshInstances[0].material = unlocked ? M.exit : M.exitLocked;
      const sc = 0.76 + (unlocked ? Math.sin(s.tick * 0.2) * 0.04 : 0);
      refs.exit.setLocalScale(sc, 0.12, sc);
    }
  }

  function frame(dt) {
    try {
      app.update(dt);
      app.render();
    } catch (e) {
      // keep the loop alive; a real failure would also surface as a console error
      throw e;
    }
  }

  return { sync, frame, app };
}
