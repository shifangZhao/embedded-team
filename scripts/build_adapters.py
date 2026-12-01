#!/usr/bin/env python3
"""Generate non-OpenCode adapters from core prompts + adapter.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "adapter.json").read_text(encoding="utf-8"))
EXPERTS = MANIFEST["experts"]


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def body(experiment_id: str) -> str:
    return (ROOT / "core" / "experts" / f"{experiment_id}.md").read_text(encoding="utf-8")


def router_body() -> str:
    return (ROOT / "core" / "router.md").read_text(encoding="utf-8")


def resolve(text: str, paths: dict) -> str:
    text = text.replace("{{SKILLS_DIR}}", paths["skills"])
    text = text.replace("{{TOOLS_DIR}}", paths["tools"])
    text = text.replace("{{RESOURCES_DIR}}", paths["resources"])
    text = text.replace("{{SAMPLES_DIR}}", paths["samples"])
    return text


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")
    print(path.relative_to(ROOT).as_posix())


def dispatch_table(root: str) -> str:
    rows = [
        "| 域 | 专家提示词 | 工具 |",
        "| --- | --- | --- |",
    ]
    for expert in EXPERTS:
        rows.append(
            f"| {expert['domain']} | `{root}/core/experts/{expert['id']}.md` | {expert['tools']} |"
        )
    return "\n".join(rows)


def build_claude() -> None:
    paths = MANIFEST["paths"]["claude-code"]
    note = (
        f"> 路径说明：技能在 `{paths['skills']}/...`，共享工具/资源/样例在 "
        f"`{paths['tools'].rsplit('/', 1)[0]}/...`；`$HOME` 是当前用户主目录。"
    )
    for expert in EXPERTS:
        text = (
            "---\n"
            f"name: {expert['id']}\n"
            f"description: {yaml_str(expert['description_en'])}\n"
            "---\n\n"
            f"{note}\n\n"
            f"{resolve(body(expert['id']), paths)}"
        )
        write(ROOT / "adapters" / "claude-code" / "agents" / f"{expert['id']}.md", text)

    command = f"""---
description: Embedded team workflow: firmware / protocol / motor control / hardware
argument-hint: <problem or request>
---

先读取 `{paths['skills']}/embedded-team/SKILL.md`，按其中的七步流程处理：

$ARGUMENTS

需要专家时，用 Task 工具派发，`subagent_type` 取以下名称：

- embedded-firmware-dev-expert
- embedded-protocol-expert
- motor-control-expert
- hardware-design-expert

每份简报按 `{paths['skills']}/embedded-team/references/handoff-contract.md` 填写，取证按 `{paths['skills']}/embedded-team/references/evidence-checklist.md` 收集。若 Task 工具不可用，按对应专家提示词自行完成该域，并在结论里注明“该域未经过子智能体隔离”。
"""
    write(ROOT / "adapters" / "claude-code" / "commands" / "embedded-team.md", command)


def build_qoder() -> None:
    paths = MANIFEST["paths"]["qoder"]
    note = "> 路径说明：`skills/...`、`tools/...`、`resources/...`、`samples/...` 均相对插件根目录。"
    for expert in EXPERTS:
        q = expert["qoder"]
        text = (
            "---\n"
            f"name: {expert['id']}\n"
            f"description: {yaml_str(expert['description_en'])}\n"
            "displayName:\n"
            f"  en: {yaml_str(q['display_en'])}\n"
            f"  zh: {yaml_str(q['display_zh'])}\n"
            "profession:\n"
            f"  en: {yaml_str(q['profession_en'])}\n"
            f"  zh: {yaml_str(q['profession_zh'])}\n"
            f"maxTurns: {q['maxTurns']}\n"
            "---\n\n"
            f"{note}\n\n"
            f"{resolve(body(expert['id']), paths)}"
        )
        write(ROOT / "adapters" / "qoder" / "agents" / f"{expert['id']}.md", text)

    skills = sorted(
        (p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")),
        key=lambda name: (name != "embedded-team", name),
    )
    plugin = {
        "name": "embedded-team",
        "displayName": "嵌入式开发团队",
        "version": MANIFEST["plugin_version"],
        "description": (
            "A self-contained embedded engineering team: a seven-step router with four "
            "tool-backed experts (firmware, protocol, motor control, hardware) and 19 offline toolkits."
        ),
        "descriptionZh": (
            "自包含的嵌入式开发团队：七步路由流程 + 四位带离线工具的专家"
            "（固件/协议/电机控制/硬件），内置 19 个工具技能。"
        ),
        "author": {"name": "shifangZhao"},
        "keywords": ["qoder-plugin", "embedded", "firmware", "hardware", "motor-control", "protocol", "workflow"],
        "skills": [f"./skills/{name}" for name in skills],
        "agents": [f"./adapters/qoder/agents/{expert['id']}.md" for expert in EXPERTS],
    }
    write(ROOT / ".qoder-plugin" / "plugin.json", json.dumps(plugin, ensure_ascii=False, indent=2))


def embed_router() -> str:
    lines = []
    seen_h1 = False
    in_fence = False
    for line in router_body().splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and line.startswith("#"):
            if not seen_h1 and line.startswith("# "):
                seen_h1 = True
                continue
            line = "#" + line
        lines.append(line)
    return "\n".join(lines).strip()


def single_agent_text(root: str) -> str:
    router = embed_router().replace("{{EMBEDDED_TEAM_ROOT}}", root)
    return f"""# Embedded Team

当任务涉及 MCU 固件、外设、通信协议、电机控制、原理图/PCB 或硬件审查时使用本工作流。

> 本适配器没有子智能体。原文中“分派专家”的步骤改为：按域读取对应专家提示词，带上角色标签依次执行；结论仍按证据等级裁决。

## 路由流程

{router}

## 专家提示词

{dispatch_table(root)}

## 工具

先读 `{root}/skills/<skill>/SKILL.md`，再从 `{root}/skills/<skill>/scripts/...` 执行。共享自检脚本在 `{root}/tools/`。数值结论要回显公式、阈值和出处，不能凭记忆给。

## 证据与输出

- 证据等级：E1 手册/SVD/勘误 > E2 官方源码 > E3 实测 > E4 代码推断 > E5 经验。
- 单 agent 模式下，每个域的结论要单独标注证据；没有交叉核验的写明“未交叉核验”。
- 最终输出按核心流程末尾的“结论卡”格式：现象、证据、根因、改动、验证、风险、未决。
"""


def build_cursor() -> None:
    root = "{{EMBEDDED_TEAM_ROOT}}"
    text = f"""---
description: Embedded team workflow for firmware, protocol, motor control, and hardware tasks
alwaysApply: false
---

{single_agent_text(root)}
"""
    write(ROOT / "adapters" / "cursor" / ".cursor" / "rules" / "embedded-team.mdc", text)


def build_codex() -> None:
    root = "{{EMBEDDED_TEAM_ROOT}}"
    text = f"""<!-- embedded-team:begin -->
# embedded-team for Codex

本文件由 `scripts/build_adapters.py` 生成。改 `core/` 或 `adapter.json` 后重新生成，不要直接改这里。

{single_agent_text(root)}
<!-- embedded-team:end -->
"""
    write(ROOT / "adapters" / "codex" / "AGENTS.md", text)


def main() -> None:
    build_claude()
    build_qoder()
    build_cursor()
    build_codex()


if __name__ == "__main__":
    main()
