"""把 prompts/ 与 knowledge/ 拼成可直接喂给模型的消息。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
KNOWLEDGE = ROOT / "knowledge"

FULL_KNOWLEDGE = [
    "xinghe-views.md",
    "anti-patterns.md",
    "genre-notes.md",
    "qidian-rules.md",
    "glossary.md",
]
LEAN_KNOWLEDGE = ["xinghe-views.md", "anti-patterns.md"]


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
) -> str:
    head = []
    if title:
        head.append(f"书名：{title}")
    if genre:
        head.append(f"分类：{genre}")
    meta = "\n".join(head) if head else "书名/分类：未提供"

    machine_block = ""
    if machine:
        brief = {
            "机器粗评分": machine["score"],
            "区间": machine["level"],
            "统计": machine["stats"],
            "命中问题": [
                {"项": f["title"], "级别": f["severity"], "证据": f["evidence"]}
                for f in machine["findings"]
            ],
        }
        machine_block = (
            "\n\n## 机器体检结果（只作参考，你可以推翻）\n"
            "```json\n"
            + json.dumps(brief, ensure_ascii=False, indent=2)
            + "\n```\n"
        )

    return (
        f"{meta}\n\n"
        "## 待审稿件\n"
        "```text\n"
        f"{draft.strip()}\n"
        "```\n"
        f"{machine_block}\n"
        "请按系统提示词的固定格式输出审稿报告。先给分数，再给三个致命问题，"
        "每条必须有原文证据，改法只写动作，不要代写正文。"
    )
