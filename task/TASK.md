# TASK — Gearworks（齿轮工坊）：PlayCanvas 3D 网格解谜闯关

> 类型：完整游戏开发题（引擎：PlayCanvas · 玩法：解谜闯关）· 难度：专家
> 交付对象：AI 模型训练与评测用完整题包（原始需求、起始工程、可复现运行环境、参考成品、可执行验收 + Agent 试玩方案）
> 起始工程：`task/initial/`（可运行的 PlayCanvas 3D 网格解谜骨架：标题/关卡加载/行走/阻挡/HUD/测试契约，5 张关卡地图在 `js/levels.js`）
> 验收程序：`verifier/`（独立实现：独立规则模型 + BFS 最优解 + 真实键盘事件回放 + goldens + 像素检查）

---

## 1. 原始需求（一句话）

在 PlayCanvas 3D 渲染的网格解谜游戏 **Gearworks** 里，玩家扮演钟表匠学徒，在 5 张手工设计的机关关卡中推动齿轮箱压住压力踏板、开启同色闸门、利用传送带与成对传送门、收集全部小齿轮并从出口离开。起始工程已有：PlayCanvas 2.25.0 渲染器、5 张关卡地图数据、标题/关卡选择/通关 DOM、行走与墙/箱阻挡、HUD 与 `window.Gearworks` 测试契约。**你的任务**：按下方三轮评审反馈（v1 → v2 → v3）实现全部目标机制，保持既有 16 项基线行为零回归，并让 `verifier/` 的全部 35 项独立检查通过。

你可以修改 `js/sim.js`（纯规则模拟）、`js/main.js`（DOM/输入/持久化/循环/契约）、`js/render.js`（PlayCanvas 渲染）、`js/audio.js`、`index.html`、`css/style.css`；**不得修改 `verifier/`、`task/initial/tests/`、`js/levels.js` 的关卡数据**。必须保持 `docs/contract.md` 中公开测试契约的完整性。

## 2. 运行环境与复现

- 依赖：PlayCanvas 2.25.0（MIT，已 vendored 在 `vendor/playcanvas.min.js`，无构建步骤、无网络）；浏览器需支持 WebGL（无头 Chrome + SwiftShader 实测可跑）；验收/基线测试需要 Python 3.12 + pytest + Playwright + 本机 Chrome/Edge/Chromium（`LV_BROWSER` 可指定）。
- 启动：`python scripts/serve.py --port 15615`（或 `scripts/run_native.ps1` / `run_native.sh`；可选 `Dockerfile` + `docker-compose.yml`；`Makefile` 提供 serve/test/bench）。
- 打开：`http://127.0.0.1:15615/`；支持 `?level=N`（1..5，直接进入该关）、`?manual=1`（手动时钟）、`?mute=1`。
- 详细规则见 `docs/rules.md`，契约见 `docs/contract.md`，复现命令见 `docs/repro.md`。

## 3. 三轮评审反馈（迭代需求）

### Round v1 —「机关动起来」（推箱、踏板、闸门、传送带、传送门）
> 评审意见：骨架只能走路，箱子推不动、机关全是死的。先把核心解谜机关做出来。

- **R1 输入与移动**：`ArrowUp/ArrowDown/ArrowLeft/ArrowRight` 与 `KeyW/KeyS/KeyA/KeyD` 等价；每按一次（非 repeat）执行一步；`event.repeat=true` 的 keydown 忽略；标题/关卡选择/结算界面忽略移动键。目标格越界、是墙 `#`、是关闭的闸门、是箱子（且不可推）时**不消耗步数**：玩家不动、`moves` 不变、`statusText='BLOCKED'`、`lastEvent='blocked'`。
- **R2 推箱**：走向箱子 `G` 时，若箱子后方一格可进入（在界内、非墙、非关闭闸门、非另一个箱子、非出口 `E`、非传送门 `a/b`、非闸门格）则推动：箱子到后一格、玩家进入箱子原格，`moves+1`，`statusText='PUSHED'`，`lastEvent='push'`；否则整步无效（同 R1 阻挡规则，`moves` 不计）。箱子不可被推入出口/传送门/闸门格；箱子可压在踏板、传送带、小齿轮、出口以外的普通地板上。
- **R3 压力踏板与闸门**：踏板 `1/2/3`（颜色 1/2/3）与闸门 `A/B/C`（同色）对应；**某颜色的全部踏板都被箱子压住时，该颜色的闸门才开启**（颜色若没有任何踏板则其闸门恒关，若没有闸门则该颜色视为开启）。玩家与箱子都不能进入关闭的闸门格；闸门开启后玩家可通行（箱子仍不可被推入闸门格）。闸门状态每步由箱子位置即时重算：箱子被推离踏板，闸门立即关闭。`getState().gatesOpen` 为长度 3 的布尔数组（颜色 1/2/3）。
- **R4 传送带**：`>` `<` `^` `v` 地砖：玩家一步的**落点**是传送带时，立即沿箭头方向再移动一格（只再移动一次，不连锁），前提是目标格在界内、非墙、非关闭闸门、无箱子；被挡则停在传送带上。箱子不受传送带影响。传送带移动不额外计步。
- **R5 传送门**：`a`/`b` 成对；玩家一步的落点（含传送带移动后的落点）是 `a` 则立即传送到 `b` 的格子，反之亦然（只传送一次）。箱子不能被推入传送门格，也不受传送门影响。传送门格算普通可站立格（可以站上去并触发传送）。
- **R6 小齿轮与出口**：`*` 为小齿轮：玩家在一步中**进入**含小齿轮的格子（移动、传送带或传送门落点）立即收集（`cogGot+1`、从 `cogsRemaining` 移除）。`E` 为出口：玩家落到出口格时若仍有小齿轮未收集 → 本步有效（计步），但`statusText='NEED COGS'`、`lastEvent='need_cogs'`、不结算；若已收集全部小齿轮 → 通关：`state='cleared'`、`cleared=true`、`statusText='CLEARED'`、`lastEvent='cleared'`。

### Round v2 —「专家级关卡与评分」（撤销/重做、重置、提示、星级、进度持久化）
> 评审意见：推错一步只能刷新页面，没有撤销、没有评分、没有进度。补全工具与进度系统。

- **R7 星级评分**：通关时按步数评星：`moves ≤ par` → **3 星**；`moves ≤ par + 4` → **2 星**；否则 **1 星**（par 见 `js/levels.js`）。`getState().stars` 为本局星数（未通关为 0）；`starsBest` 为该关历史最高星数。
- **R8 撤销/重做/重置/提示**：
  - `Z` 撤销：回退到上一步前的完整状态（玩家、箱子、剩余小齿轮、步数），`statusText='UNDONE'`、`lastEvent='undo'`，并压入重做栈；无历史或已通关（`cleared`）时无效。
  - `Y` 重做：恢复被撤销的一步，`statusText='REDONE'`、`lastEvent='redo'`；无重做栈或已通关时无效；任何新的有效移动清空重做栈。
  - `R` 重置当前关：恢复初始玩家/箱子/全部小齿轮，`moves=0`，清空撤销/重做栈，提示次数重置为 3、`hintText=''`，`statusText='READY'`、`lastEvent='reset'`、`state='playing'`（已通关界面按 R 也可重开本关）；`tick` 不变；进度/最高星数保留。
  - `H` 提示：每关 3 次。每次按下消耗 1 次，`hintText = levels[level-1].hints[消耗前剩余次数对应顺序]`（第 1 次 → hints[0]，第 2 → hints[1]，第 3 → hints[2]），`statusText='HINT: ' + hintText`、`lastEvent='hint'`；次数用尽后再按 → `statusText='NO HINTS LEFT'`、`lastEvent='hint_empty'`（`hintText` 保持上一次文本）。提示不改变玩家/箱子/步数/历史。已通关/非 playing 状态按 H 无效。`R` 后提示次数恢复 3。
- **R9 通关流程与界面**：通关显示 `#screen-cleared`（`#cleared-title` = `LEVEL {n} CLEARED`，`#cleared-stats` = `MOVES {moves} · PAR {par} · STARS {stars}/3`，`#btn-next` 在 1–4 关显示 `下一关 (Enter)`、第 5 关显示 `完成 (Enter)`，`#btn-replay` 显示 `重玩 (R)`）。通关后：`Enter` 或 `#btn-next` → 下一关全新开局（第 5 关则回标题）；`R` 或 `#btn-replay` → 重开本关；`L` → 关卡选择。通关状态下的移动/撤销/重做/提示键一律无效。
  - 标题：`Enter` 或 `#btn-start` → 开始**第一个未通关的关卡**（全部通关则从第 1 关开始）；`L` 或 `#btn-levels` → 关卡选择（`state='levels'`，`#screen-levels` 可见）；`L`/`Esc`/`#btn-close-levels` → 回标题。
  - 关卡选择：`#lvl-btn-{i}` 文本 `LEVEL {i} · {stars}/3`（`stars` 为该关历史最高星数），点击进入该关全新开局。
  - 标题进度行 `#title-progress` = `CLEARED {clearedCount}/5 · STARS {totalStars}`。
- **R10 进度持久化**：通关时若成绩更好则更新并写入 `localStorage['gw.progress.v1'] = {"version": 1, "levels": [{"cleared": bool, "bestMoves": int, "stars": 0..3} × 5], "updatedAt": <ISO 时间字符串>}`：`bestMoves` 取更小值（0 表示未通关），`stars` 取更大值；更差的成绩不得覆盖已保存的最佳（`cleared` 一旦为 true 保持 true）。页面加载时安全读取并清洗：坏 JSON、缺字段、非法类型/负数/越界星数 → 回退/截断（`stars` 夹在 0..3 并取整、`bestMoves` 取非负整数、`cleared=false` 的条目归零），不得抛出异常或产生 console 报错。`window.Gearworks.resetProgress()` 清空内存进度与 `localStorage['gw.progress.v1']` 并回到标题。
- **R11 HUD 文本**：`#hud-level`=`LEVEL {level}/5`、`#hud-moves`=`MOVES {moves}`、`#hud-par`=`PAR {par}`、`#hud-cogs`=`COGS {cogGot}/{cogTotal}`、`#hud-hints`=`HINTS {hintsLeft}`、`#hud-status`=`{statusText}`；`#level-name` 为关卡名（标题/关卡选择时为 `Gearworks`）。标题/关卡选择时 HUD 为 `LEVEL 0/5`、`MOVES 0`、`PAR 0`、`COGS 0/0`、`HINTS 0`、`READY`。所有文本必须在每次状态变化后立即与 `getState()` 一致。

### Round v3 —「像个产品」（URL 参数、边缘情形、可访问性、性能）
> 评审意见：刷新参数不能直达关卡；边界情况（空撤销、通关后按键、脏存储）会崩；另外验收要用无头浏览器跑，请把契约与性能做扎实。

- **R12 URL 参数**：`?level=N`（1..5）加载后直接进入该关全新开局（`state='playing'`，非数字/越界/0 则回退标题）；`?manual=1` 加载即使用手动时钟；`?mute=1` 静音音频（音频默认关闭，`M` 切换）。同一 `?level=3&manual=1` 刷新后状态与操作结果可复现。
- **R13 边缘情形与零错误**：
  - 标题/关卡选择界面按移动、`Z/Y/R/H` 全部忽略；空撤销/空重做/空历史无副作用；通关后 `Z/Y/R` 之外（`R` 可重开）的走/撤销/重做/提示无效；未知按键忽略。
  - 从标题 `L`/`Esc`/按钮往返关卡选择不改变进度；`toTitle()`/`openLevels()`/`closeLevels()`/`startLevel(n)` 契约与按键行为一致。
  - 全流程（加载→标题→关卡选择→全部 5 关通关→刷新）`console.error` 与未捕获异常数量为 0。
- **R14 可访问性与像素渲染**：`#game[role="img"]` 且 `aria-label` 非空；`#hud`、`#level-name` 设 `aria-live="polite"`；所有可见按钮有可读文本或 `aria-label`。PlayCanvas 3D 场景必须真实渲染（无头 Chrome SwiftShader 下 canvas 截图：亮像素占比 > 12%、与背景色不同的采样像素 > 6%、不同颜色数 ≥ 10），玩家移动/推箱/开门后画面必须重绘变化（采样差异 > 0.08% / 0.2%），第 5 关（13×8 最大场景）同样满足。
- **R15 性能预算**：`stepTicks(2000)` ≤ 800 ms；第 5 关实时模式 120 帧 rAF 间隔中位数 ≤ 45 ms、p95 ≤ 90 ms、最大 ≤ 300 ms（构建机无头 SwiftShader 实测约 20/25/30 ms）；1000 次 `getState()` ≤ 400 ms；`startLevel` 含 PlayCanvas 场景重建平均 ≤ 900 ms。
- **R16 契约完整性**：`window.Gearworks = {version:'1.0', getState(), startLevel(n), toTitle(), openLevels(), closeLevels(), resetProgress(), stepTicks(n), resumeClock(), isManualClock()}` 必须与初始工程保持同名同义（见 `docs/contract.md`）；`js/levels.js` 的 5 张地图、关卡名、par 与提示文本不得改动（G01 会逐字段比对独立规格副本）。

## 4. 验收标准（对应客户 5 条）

1. **完整题**：原始需求（第 1、3 节）、起始工程（`task/initial/`）、可复现运行环境（第 2 节 + `docs/repro.md`）、参考成品（`solution/reference/`）齐全；`python tools/check_package.py` 输出 `4/4 parts present`。
2. **能运行、可玩、可验收**：`python scripts/serve.py` 后浏览器可玩完整 5 关；`solution/reference/` 通过全部 35 项 verifier 检查，`task/initial/` 在全部 20 项目标检查上失败、仅 15 项基线/性能/静态检查通过（见 `logs/verifier-*.log`、`verifier/report.json`、`verifier/initial-report.json`）。
3. **至少一种验收材料（本包两种都交）**：可执行测试程序 `verifier/`（独立 `gwmodel.py` 规则模型 + BFS 最优解 + 真实键盘回放 + 逐字段比对 + Playwright 截图取像素）；Agent 试玩方案 `PLAYTEST.md` + `rubric.md/json`。
4. **每项验收对应原始需求、有明确达标条件**：R1–R16 编号 + 数值阈值/状态机/时限；`rubric.json` 中 requirement → checks → rubric 映射；`verifier/goldens.json` 固定每关 par、BFS 最优路径与通关状态摘要（sha256），离散字段零容差。
5. **来源与授权**：全部代码/关卡/文档原创（MIT + CC-BY-4.0 + CC0）；PlayCanvas 2.25.0 以 MIT 许可 vendored 并附 LICENSE；见 `LICENSE`、`SOURCES.md`、`THIRD-PARTY.md`、`UNIQUENESS.md`。

## 5. 关卡一览（详见 `js/levels.js` / `docs/rules.md`）

| 关 | 名称 | 尺寸 | par（BFS 最优步数） | 机关 |
| --- | --- | --- | --- | --- |
| 1 | First Gear | 9×6 | 8 | 推箱→踏板 1→闸门 A、1 个小齿轮 |
| 2 | Conveyor | 11×7 | 11 | 踏板 1、闸门 A、传送带 `>`、小齿轮 |
| 3 | Twin Colors | 11×7 | 26 | 双色踏板 1/2 与双闸门 A/B、2 箱 2 齿轮 |
| 4 | Portal Loop | 12×8 | 27 | 双色、2 箱、传送带、成对传送门 a/b、2 齿轮 |
| 5 | Clocktower Core | 13×8 | 26 | 双色、2 箱、传送带、传送门、2 齿轮、多段闸门竖井 |

## 6. 非目标（明确不做）

- 不做联机、账号、云存档、排行榜、关卡编辑器或随机生成关卡。
- 不引入 PlayCanvas 之外的新依赖、不新增第三方素材（所有 3D 造型由 PlayCanvas 基础几何体程序化拼装）。
- 不修改 `verifier/`、`task/initial/tests/`、`tools/`、`js/levels.js` 的数据内容。
- 不要求触控/手柄支持（键盘 + DOM 按钮即可）；音效默认关闭（`M` 切换，不得因音频产生 console error）。
