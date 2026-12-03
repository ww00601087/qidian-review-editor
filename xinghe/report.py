"""报告渲染：机器体检 + 模型审稿，合成一份 Markdown。"""

from __future__ import annotations

import json
from datetime import date

SEV = {"high": "高", "mid": "中", "low": "低"}

CHECK_ROWS = [
    ("字数", lambda s: f"{s['chars']} 字"),
    ("段落", lambda s: f"{s['paragraphs']} 段，最长 {s['longest_paragraph']} 字"),
    ("对话占比", lambda s: f"{s['dialogue_ratio']:.0%}"),
    ("设定密度（开头30%）", lambda s: f"{s['setting_density']:.0%}"),
    ("抽象大词", lambda s: f"{s['abstract_hits']} 次"),
    ("AI 高频词", lambda s: f"{s['ai_hits']} 次"),
    ("对称句式", lambda s: f"{s['parallel_hits']} 处"),
    ("讲义式旁白", lambda s: f"{s['explain_hits']} 处"),
    ("章末钩子", lambda s: s.get("hook_note") or "、".join(s["hook_words"]) or "无"),
    ("平均句长", lambda s: f"{s['avg_sentence_len']} 字"),
]


def render_machine(result: dict) -> str:
    s = result["stats"]
    lines = [
        f"# 机器体检｜{result.get('title') or '未命名稿件'}",
        "",
        f"- 机器粗评分：**{result['score']} / 100**（{result['level']}）",
        "- 说明：机器只数得出形式问题，分数只作参考，最终判断在下面的模型审稿。",
        "",
        "## 统计",
        "",
        "| 项 | 值 |",
        "|---|---|",
    ]
    for name, fn in CHECK_ROWS:
        lines.append(f"| {name} | {fn(s)} |")

    lines += ["", "## 命中的问题", ""]
    if not result["findings"]:
        lines.append("没有命中明显的形式问题。别高兴太早，故事好不好看机器看不出来。")
    for f in result["findings"]:
        lines += [
            f"### [{SEV[f['severity']]}] {f['title']}",
            "",
            f"- 证据：{f['evidence']}",
            f"- 为什么：{f['why']}",
            f"- 改法：{f['fix']}",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


def render_review(
    llm_text: str,
    result: dict,
    model: str,
    genre: str = "",
) -> str:
    head = [
        f"# 星河口径审稿｜{result.get('title') or '未命名稿件'}",
        "",
        f"- 日期：{date.today().isoformat()}",
        f"- 模型：{model}",
    ]
    if genre:
        head.append(f"- 分类：{genre}")
    head += [
        f"- 机器粗评分：{result['score']} / 100（{result['level']}）",
        "",
        "> 本报告由「星河口径审稿 Agent」生成。它模拟星河公开发言中的审稿口径，"
        "不是星河本人，也不代表阅文/起点。引用其观点处已标注来源类型。",
        "",
        "---",
        "",
    ]
    return "\n".join(head) + llm_text.strip() + "\n"


def render_json(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
