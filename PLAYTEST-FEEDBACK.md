# 试玩反馈 — Gearworks (`PLAYTEST-FEEDBACK.md`)

按 `PLAYTEST.md` + `rubric.md` 执行的实测试玩记录。试玩者为交付 Agent 的自动化试玩：
无头 Chrome（SwiftShader WebGL）+ `verifier/` 的独立 BFS 最优解以真实键盘事件回放 + DOM/像素检查；
未使用真人试玩。

## 1. 试玩场次

| 场次 | 关卡 | 操作 | 结果 | 关键数据 | 证据 |
| --- | --- | --- | --- | --- | --- |
| P1 最优通关 | 1 First Gear | 方向键 8 步（BFS 最优） | CLEARED 3 星 | pushes 1、cog 1/1、`MOVES 8 · PAR 8 · STARS 3/3` | `goldens.json` G02.L1、`checks-reference.json` G02 |
| P2 最优通关 | 2 Conveyor | WASD 11 步（BFS 最优，末步经传送带进出口） | CLEARED 3 星 | pushes 1、传送带入出口 | G02.L2 |
| P3 最优通关 | 3 Twin Colors | 方向键 26 步（BFS 最优） | CLEARED 3 星 | pushes 4、双色闸门 A/B | G03.L3 |
| P4 最优通关 | 4 Portal Loop | WASD 27 步（BFS 最优） | CLEARED 3 星 | pushes 3、a↔b 传送、传送带 (8,4)→(9,4) | G03.L4 |
| P5 最优通关 | 5 Clocktower Core | 方向键 26 步（BFS 最优） | CLEARED 3 星；Enter 后回标题 | pushes 5、B→A 竖井、CLEARED 3/5 · STARS 9 | G03.L5 + session_end |
| P6 全流程 | 1→5 连续 | 98 次真实按键 + 4 次 Enter | 5/5 通关 | `CLEARED 5/5 · STARS 15`、localStorage 5 关 bestMoves=par | F15、`optimal-replays-reference.json` |
| P7 非最优 | 1 | 先右左浪费 2 步，再最优（10 步） | CLEARED 2 星 | 最佳进度保持 8 步/3 星不被覆盖 | F07 / F12 |
| P8 非最优 | 1 | 浪费 8 步后最优（16 步） | CLEARED 1 星 | `STARS 1/3`，最佳仍 8/3 | F07 |
| P9 失败路径 | 1 | 先不拿齿轮直接踩出口（第 6 步） | NEED COGS | 未通关、计步；拿齿轮后第 12 步通关 2 星 | F06 |

## 2. 按 rubric 评分（自动化试玩对照）

| 维度 | 得分 | 依据 |
| --- | --- | --- |
| T1 第一关机制 | 4/4 | 推箱到踏板开闸门、锁出口 `NEED COGS`、集齿轮通关；G02.L1/F02/F03/F06 全过 |
| T2 工具（撤销/重做/重置/提示） | 4/4 | 4 步撤销/重做/新移动清重做栈/通关禁用；R 重置含提示与历史；3 条提示 + NO HINTS LEFT（F08–F10）；HUD 文本精确（F13） |
| T3 传送带与传送门 | 4/4 | 第 2 关传送带进洞（G02.L2）、第 4 关传送带 + 双向传送门 + 箱子不可进传送门（F04/F05/G03.L4） |
| T4 双色机关与专家关卡 | 4/4 | L3 独立验证颜色独立与推离关闸（F03）；L3/L5 均 26 步 3 星最优（G03） |
| T5 星级与进度 | 4/4 | 3/2/1 星阈值（F07/F06）、进度只升不降（F07/F12）、刷新保留（F12）、脏数据清洗（F12） |
| T6 全流程与边缘 | 4/4 | 全流程 5/5 15 星（F15）、URL/边缘（F14/F16）、可访问性与像素（U02/U03）、性能（P01–P03）、契约与规格（G01/REG） |
| **总分** | **24/24** | 通过线 ≥16 且 T4 ≥2 —— 通过 |

5 条验收标准 A1–A5：全部满足（见 `package-report.json`、`verifier/report.json`）。

## 3. 试玩中发现的问题 / 观察

1. **关卡设计迭代**：初稿第 2/3/4 关存在绕过闸门的捷径，被 BFS 求解器当场发现并重做地图
   （封闭右区/出口房、传送门分置两室、传送带进竖井）；最终 par 均为 BFS 真最优。
2. **规则边界确认**：箱子不可被推入出口/传送门/闸门格；传送带只搬玩家且只搬一次；单个传送门
   落点只触发一次；出口未集齐齿轮时计步但给 `NEED COGS`。
3. **性能观察**：覆盖层 `backdrop-filter: blur` 在 SwiftShader 下把 rAF 中位从 25 ms 拉到 55 ms，
   已移除；移除后 5 关最大场景 rAF 中位 25 ms、p95 25 ms。
4. **难度观察**：第 3–5 关最优解 26–27 步且推箱不可逆错误多（推入死角需撤销），符合专家难度；
   第 1–2 关 8/11 步适合入门与机制教学。
5. **已知限制**：音效默认关闭；无触控手势；容器路径未在构建机实测（无 Docker）。

## 4. 结论

题包可玩、可验收、可复现；建议客户按 A1–A5 复评。按用户指示当前未推送 GitHub、未提交
ClawHunt，等待进一步指令后再交付。
