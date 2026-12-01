---
description: Embedded team workflow: firmware / protocol / motor control / hardware
argument-hint: <problem or request>
---

先读取 `$HOME/.claude/skills/embedded-team/SKILL.md`，按其中的七步流程处理：

$ARGUMENTS

需要专家时，用 Task 工具派发，`subagent_type` 取以下名称：

- embedded-firmware-dev-expert
- embedded-protocol-expert
- motor-control-expert
- hardware-design-expert

每份简报按 `$HOME/.claude/skills/embedded-team/references/handoff-contract.md` 填写，取证按 `$HOME/.claude/skills/embedded-team/references/evidence-checklist.md` 收集。若 Task 工具不可用，按对应专家提示词自行完成该域，并在结论里注明“该域未经过子智能体隔离”。
