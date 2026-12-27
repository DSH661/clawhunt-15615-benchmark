# 评分细则 — Gearworks (`rubric.md`)

同时用于 Agent 试玩（T1–T6，`PLAYTEST.md`）与五条客户验收标准（A1–A5）。机器可读版本见
`rubric.json`（含 R1–R16 → verifier check → rubric 的三级映射）。

## 一、试玩目标分档（每项 0–4 分，满分 24）

| 维度 | 0 分 | 1 分 | 2 分 | 3 分 | 4 分 |
| --- | --- | --- | --- | --- | --- |
| T1 第一关机制 | 无法开始/移动 | 能走但不会推箱/开门 | 通关第 1 关但 > par+4 | 通关第 1 关且 ≤ par+4 | 8 步最优 3 星通关且理解踏板/闸门规则 |
| T2 工具（撤销/重做/重置/提示） | 无这些键 | 只会重置 | 撤销/重置可用 | 撤销/重做/重置/3 条提示均正确，用尽提示有提示文案 | 另验证新移动清空重做栈、R 重置提示与历史、通关后撤销无效 |
| T3 传送带与传送门 | 不会用 | 只过第 2 关（传送带） | 传送带与传送门单向可用 | 完成第 4 关（27 步）且理解箱子不受传送门影响 | 另验证传送带被挡停住、传送门二次触发、箱子不可推入传送门 |
| T4 双色机关与专家关卡 | 未到第 3 关 | 只过第 3 关 | 过第 3 关与第 5 关之一 | 第 3、5 关均通关（≤ par+4） | 第 3、5 关均 3 星最优（26/26 步）且能解释推离踏板关闸门 |
| T5 星级与进度 | 无星/无进度 | 通关有星但刷新丢失 | 刷新后最高星保留 | 最佳步数/星数不被差成绩覆盖、关卡按钮显示星数 | 另验证损坏存储回退、resetProgress 清空、`updatedAt` 字段 |
| T6 全流程与边缘 | 无法通关 | 只能单关 | 能连续通关但流程卡住 | 5 关全通回标题 5/5 15 星，按钮文案正确 | 另验证 `?level=&manual=1`、通关后无效键、标题/关卡选择往返无副作用 |

通过线：总分 ≥ 16/24 且 T4 ≥ 2。

## 二、五条客户验收标准（A1–A5）

| 编号 | 验收标准 | 通过条件（证据） | 对应 verifier 组 |
| --- | --- | --- | --- |
| A1 | 一道完整的「解谜闯关·PlayCanvas」题：原始需求、起始工程/素材、运行环境、参考成品齐全 | `task/TASK.md`、`task/docs/*`、`task/initial/`、`solution/reference/` 齐全；`tools/check_package.py` 输出 `4/4 parts present` | package-report.json、task/、solution/ |
| A2 | 参考工程能在所述环境运行，游戏可玩、任务可验收 | 无头 Chrome + SwiftShader WebGL 实跑 reference 35/35 PASS、initial 15/35 FAIL（20 项目标检查失败）；5 关最优解 8/11/26/27/26 步真实按键回放通过 | G01–G03、F01–F16、U01–U05、P01–P03、REG01–REG08 |
| A3 | 至少一种验收材料（可执行测试程序，或 Agent 试玩方案含 rubric；两种更佳） | `verifier/` 可执行 35 项；`PLAYTEST.md` + `rubric.md/json` + `PLAYTEST-FEEDBACK.md`；证据 `verifier/report.json`、`verifier/evidence/`、`logs/` | verifier/、PLAYTEST.md、rubric.json |
| A4 | 每项验收对应原始需求、有明确达标条件 | R1–R16 编号 + 数值阈值/状态机/时限；`rubric.json` 中 requirement→checks→rubric；`goldens.json` par/最优路径/sha256 摘要 | rubric.json、TASK.md、goldens.json |
| A5 | 附工程与素材来源及授权说明 | `LICENSE`（MIT + 明确允许 AI 训练/评测/改写）、`SOURCES.md`、`THIRD-PARTY.md`（PlayCanvas 2.25.0 MIT 及许可证）、`UNIQUENESS.md`、`MANIFEST.sha256` | provenance part |

## 三、判别力（出题质量门槛）

- 初始 workspace 必须在全部 20 项目标检查失败（`verifier/initial-report.json`：15/35，仅 G01、
  U03–U05、P01–P03、REG01–REG08 通过）。
- 7 类偷懒/不完整实现（S1 不可推箱、S2 闸门恒开、S3 传送带无效、S4 传送门无效、S5 出口无视小齿轮、
  S6 恒 3 星、S7 不持久化）必须全部 FAIL 且命中各自 `must_fail`（`verifier/discrimination-report.json`）。
- 结构不同的第二套正确实现（ALT：模块级 reducer + 扁平不可变状态）必须 35/35 PASS 且复现全部
  golden 摘要。
- 难度目标：5 张手工关卡、最优解 26–27 步的第 3–5 关需要多步规划（推箱顺序、站位、颜色机关、
  传送门/传送带联动），叠加 16 条需求、持久化清洗、可访问性与 WebGL 渲染/性能约束；轻量模型
  通常只能完成前两关与部分机制。

## 四、评分记录表

| 项 | 得分（0–4） | 证据/备注 |
| --- | --- | --- |
| T1 |  |  |
| T2 |  |  |
| T3 |  |  |
| T4 |  |  |
| T5 |  |  |
| T6 |  |  |
| 总分 |  /24 | 通过线 ≥ 16 且 T4 ≥ 2 |
| A1–A5 |  /5 | 全部满足为通过 |
