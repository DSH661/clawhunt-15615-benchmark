# AI 开发轨迹 — Gearworks (`AI-DEVLOG.md`)

记录交付本单（ClawHunt #15615，PlayCanvas·解谜闯关·专家）时参考成品从零到通关的真实开发与自测
轨迹（命令与输出均在本机实跑，原始日志见 `logs/`）。工具链：Python 3.12.10、Playwright 1.66.1、
Google Chrome 159 无头（`--use-angle=swiftshader --enable-unsafe-swiftshader`）、Node 22（仅 dev 冒烟）、
PlayCanvas 2.25.0（npm vendored）。

## 阶段 0 — 读题、引擎验证与规格

- 读 `GET /api/v1/problems/15615`：B2 PlayCanvas·解谜闯关·专家、5 条验收标准、加分项（设计改版、
  AI 轨迹、试玩反馈）。
- npm 安装 `playcanvas@2.25.0`（MIT，`playcanvas.min.js` 2,985,713 字节）→ vendored 到 `vendor/`。
- 引擎冒烟（dev/probe）：无头 Chrome WebGL2 可用（`pc.version = 2.25.0`，SwiftShader）；
  `app.start()` 内部 rAF 不便控制 → 改为自建 rAF 循环调用 `app.update(dt); app.render()`，
  `preserveDrawingBuffer: true` 下 Playwright 元素截图可解码（纯 Python PNG 解码 `pngmini.py`：
  960×540、亮像素 98%、13 色）。
- 定规则并写独立 Python 模型 `gwmodel.py`（推箱/踏板闸门/传送带/传送门/齿轮/出口/撤销重做/提示/
  星级）+ BFS 求解器；以它为唯一规格副本，后续 JS 实现与其逐字段对齐。

## 阶段 1 — 关卡设计与 BFS 验证（真实迭代）

- 初稿 5 关逐关 BFS：先发现模型 bug（`plates_by_color` 存了带颜色三元组导致放置的箱子永远
  `in crates` 为假 → 第 1 关无解）；修复后第 1 关 8 步、第 2 关 11 步。
- 初稿第 2/3/4 关被 BFS 找到「绕过闸门」的捷径（出口房/右区与主区相邻处没封墙）→ 重新设计地图
  （第 2 关右区整列封墙仅留闸门；第 3 关出口房 2×2 由墙围住、闸门 B→A 竖直串联；第 4 关左右
  两室由整列墙隔开、传送门 a/b 各在一侧、右室传送带 `>` 送进竖井）。
- 最终 5 关 BFS 最优：8 / 11 / 26 / 27 / 26 步（求解耗时 <0.5 s/关），作为 `par` 固化进
  `js/levels.js` 与 verifier 的 `LEVELS_DATA`；检查每关最优解用到的机制（推箱次数：1/1/4/3/5）。

## 阶段 2 — 参考成品（`solution/reference`）

- `js/sim.js`（纯规则，~380 行）：parseLevels + createSim；move/undo/redo/resetLevel/hint/
  startLevel/toTitle/openLevels/nextAfterClear/addTicks/setProgress/snapshot；状态串
  READY/MOVED/PUSHED/BLOCKED/NEED COGS/CLEARED/UNDONE/REDONE/HINT: …/NO HINTS LEFT。
- `js/render.js`（PlayCanvas）：创建 app/camera/两盏方向光/材质表（墙、箱、齿轮、玩家、闸门 3 色、
  踏板 3 色亮/暗、传送带箭头、传送门 a/b、出口锁定/解锁），`buildBoard(snapshot)` + `sync` 增量更新
  （玩家上下浮动、齿轮旋转、闸门降下变暗、出口脉冲），`frame(dt)` 执行 `app.update+render`。
- `js/main.js`：键盘/按钮 → 同步 action → 立即 `paintNow()`（sync+render+DOM）→ rAF 循环继续动画；
  `localStorage gw.progress.v1` 读写与清洗；URL `level/manual/mute`；`window.Gearworks` 契约。
- `index.html` + `css/style.css`：Canvas #game + HUD 6 段 + `#level-name` + 标题/通关/关卡选择覆盖层
  + 数据 URI favicon（避免 404）。
- 冒烟（dev/gprobe）：Enter 开局、L1 8 步通关（3 星、进度写入含 updatedAt）、Enter 进 L2、
  控制台 0 报错；截图目视确认 3D 棋盘/墙/闸门（红）/踏板/箱子/小齿轮/玩家渲染正常。
- 性能调优：初测通关覆盖层下 rAF 中位 55 ms（`.screen` 的 `backdrop-filter: blur(2px)` 在
  SwiftShader 上很慢）→ 去掉 blur → rAF 中位 20–25 ms、p95 25–30 ms、max 30 ms。

## 阶段 3 — 起点工程与基线测试

- `task/initial/js/sim.js`：只保留关卡加载、移动/墙/箱/闸门阻挡（闸门恒关）、步数计数、
  `stepTicks` tick 计数、toTitle/openLevels；undo/redo/resetLevel/hint/nextAfterClear 为空桩。
- `task/initial/js/main.js`：标题 Enter/按钮开始第 1 关、移动键、HUD 同步、契约（无持久化、
  无撤销/提示、无 URL level）。
- 16 项基线测试 `tests/test_baseline.py`（B01–B16）+ `conftest.py`（Playwright + 本地
  Chrome/Edge/Chromium + SwiftShader 参数 + 内置纯 Python PNG 解码）。修正 B09 的 tick 竞态
  （先 `stepTicks(0)` 切手动时钟再断言增量）。
- 结果：initial 16/16 通过；`LV_TARGET=solution/reference` 也 16/16 通过。

## 阶段 4 — 独立 verifier（35 项）与 goldens

- `verifier/gwmodel.py`（独立规则+BFS+关卡规格副本）、`pngmini.py`（PNG 解码/统计/差分）、
  `common.py`（服务器/浏览器/GamePage/比较器）、`checks_goldens.py`（G01–G03）、
  `checks_functional.py`（F01–F16）、`checks_ui.py`（U01–U05）、`checks_perf.py`（P01–P03）、
  `checks_regression.py`（REG01–REG08）、`run_verifier.py`。
- G01 逐字段比对 5 关规格；G02/G03 用 BFS 最优路径经真实按键回放（L2/L4 用 WASD，其余方向键），
  每步比对 player/crates/cogs/moves/gatesOpen/status/lastEvent/undoCount/redoCount，并对通关状态
  与进度取 sha256 摘要存入 `goldens.json`。
- 调试记录（真实失败 → 修复）：
  - F01 误以为 (4,2) 是地板（实际是墙柱）→ 改走 (3,3) 并在关闭闸门 (4,3) 验证 BLOCKED；
  - F05 在传送门上按左（b 左侧是墙）→ 改为离开到 (8,6) 再左进 b 回 a、再经 (2,6) 回 a 触发；
  - F09 前置条件写成未撤销的 moves==5 → 修正；
  - F11 误以为 L3 已通关（实际只进入未解）→ 补解 L3 后流程与 CLEARED 4/5·12 星；
  - U02 `pngmini.stats` 不含 w/h 键 → 先 decode 再断言 960×540；
  - U04 在 playing 态按 L（设计只在标题/通关/关卡选择生效）导致超时 → 修正流程；
  - REG06 在实时时钟下 tick 竞态偶发 → 先 `stepTicks(0)` 切手动时钟再断言。
- goldens 生成：pars {1:8,2:11,3:26,4:27,5:26}；G02 L1 8 步/L2 11 步 3 星；G03 L3 26/L4 27/L5 26 步
  3 星、session_end {title, clearedCount 3, totalStars 9}；摘要写入 `verifier/goldens.json`。
- 结果：reference 35/35 PASS（≈45 s）；initial 15/35 FAIL（20 项目标检查失败：G02、G03、F01–F16、
  U01、U02）。

## 阶段 5 — 判别力（7 个偷懒变体 + ALT 第二实现）

- 变体（`variants/*/variant.json` 对 `solution/reference/js/sim.js` 做单点替换，每处 find 唯一）：
  S1 不可推箱、S2 闸门恒开、S3 传送带无效、S4 传送门无效、S5 出口无视小齿轮、S6 恒 3 星、
  S7 不写进度钩子。
- ALT（`ALT-functional-reducer`）：把 `js/sim.js` 重写为模块级纯函数 + 扁平不可变状态对象 +
  `{state, progress, move, ...}` 控制器（数值方向索引、独立结构），首次运行即 35/35 PASS 并复现
  全部 golden 摘要。
- 修正 S2 预期：该变体下 G02 仍 PASS（最优回放在压好踏板后才比较 gatesOpen）、F04 因 gatesOpen
  与模型不符而 FAIL → 调整 must_fail/must_pass。
- 结果：`check_discrimination.py` → `overall ok: True`（7/7 变体按预期 FAIL 并命中 must_fail，
  ALT PASS 35/35）。

## 阶段 6 — 打包与日志（未提交，等待指示）

- 运行并保存原始输出：`logs/pytest-initial.log`、`logs/pytest-reference.log`、
  `logs/bench-initial.json`、`logs/bench-reference.json`、`logs/verifier-*.log`、
  `logs/discrimination.log`、`logs/clean-repro.log`、`logs/check_package.log`。
- `tools/check_package.py`（4 部分 + 证据 + MANIFEST 校验 + 确定性 `package-report.json`）与
  `tools/make_manifest.py`；`package-report.json`、`MANIFEST.sha256` 由 clean-room 流程生成。
- 按用户指示：**未推送 GitHub、未向 ClawHunt 提交 solution**；状态保存在
  `build/15615/STATE.md`，等待进一步指令。
