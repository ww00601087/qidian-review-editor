"""把 prompts/ 与 knowledge/ 拼成可直接喂给模型的消息。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
KNOWLEDGE = ROOT / "knowledge"

FULL_KNOWLEDGE = [
    "editor-x-views.md",
    "anti-patterns.md",
    "genre-notes.md",
    "qidian-rules.md",
    "glossary.md",
]
LEAN_KNOWLEDGE = ["editor-x-views.md", "anti-patterns.md"]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def build_system(lean: bool = False) -> str:
    files = LEAN_KNOWLEDGE if lean else FULL_KNOWLEDGE
    blocks = [read_text(PROMPTS / "system.md")]
    for name in files:
        blocks.append(f"\n\n<!-- knowledge: {name} -->\n" + read_text(KNOWLEDGE / name))
    return "\n".join(blocks)


def build_user(
    draft: str,
    title: str = "",
    genre: str = "",
    machine: dict | None = None,
    chapters_brief: str = "",
) -> str:
    head = []
    if title:
        head.append(f"书名：{title}")
    if genre:
        head.append(f"分类：{genre}")
    meta = "\n".join(head) if head else "书名/分类：未提供"

    machine_block = ""
    if machine:
        stats = machine.get("stats") or {
            "章数": machine.get("global", {}).get("count"),
            "总字数": machine.get("global", {}).get("total_chars"),
            "钩子分布": machine.get("global", {}).get("hook_counts"),
            "平均设定密度": machine.get("global", {}).get("avg_setting_density"),
            "平均对话占比": machine.get("global", {}).get("avg_dialogue_ratio"),
        }
        brief = {
            "机器粗评分": machine.get("score"),
            "区间": machine.get("level"),
            "统计": stats,
            "命中问题": [
                {"项": f["title"], "级别": f["severity"], "证据": f["evidence"]}
                for f in machine.get("findings", [])
            ],
        }
        machine_block = (
            "\n\n## 机器体检结果（只作参考，你可以推翻）\n"
            "```json\n"
            + json.dumps(brief, ensure_ascii=False, indent=2)
            + "\n```\n"
        )

    chapter_block = ""
    if chapters_brief:
        chapter_block = (
            "\n\n## 多章结构摘要（共 " + str(machine.get("global", {}).get("count", 0) if machine else 0) + " 章）\n"
            + chapters_brief
            + "\n\n这是多章稿。除了开篇的代入感，还要判断：三章有没有递进、"
            "钩子有没有重复、主角有没有输过、对手有没有真动手。"
        )

    return (
        f"{meta}\n\n"
        "## 待审稿件\n"
        "```text\n"
        f"{draft.strip()}\n"
        "```\n"
        f"{chapter_block}"
        f"{machine_block}\n"
        "请按系统提示词的固定格式输出审稿报告。先给分数，再给三个致命问题，"
        "每条必须有原文证据，改法只写动作，不要代写正文。"
    )
