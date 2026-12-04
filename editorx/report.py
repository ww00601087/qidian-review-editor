"""报告渲染：机器体检 + 模型审稿，合成一份 Markdown。"""

from __future__ import annotations

import json
from datetime import date

SEV = {"high": "高", "mid": "中", "low": "低"}

NOTE = "> 以上仅供参考，如果和你的意向违背，就当我抽风了。"


def _note(text: str) -> str:
    return text.rstrip() + "\n\n" + NOTE + "\n"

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
    ("句长波动", lambda s: f"CV {s.get('sentence_cv', 0):.2f}"),
    ("段落长度波动", lambda s: f"CV {s.get('paragraph_cv', 0):.2f}"),
    ("破折号", lambda s: f"每千字 {s.get('dash_per_k', 0):.1f} 次"),
    ("提示语/空转句", lambda s: f"{s.get('prompt_colon_hits', 0)} 处"),
    ("对话语气词", lambda s: f"每百字 {s.get('tone_per_100', 0):.1f} 个（对话 {s.get('dialogue_paragraphs', 0)} 段）"),
    ("伪精确量词", lambda s: f"每千字 {s.get('fake_precision_per_k', 0):.1f} 处"),
    ("「的」密度", lambda s: f"每百字 {s.get('de_per_100', 0):.1f} 个"),
    ("语气标签", lambda s: f"每千字 {s.get('tone_label_per_k', 0):.1f} 处"),
    ("生理反应 / 冷静类词", lambda s: f"{s.get('body_reaction_hits', 0)} 处 / {s.get('calm_hits', 0)} 处"
        + ("（设定已声明冷静，豁免）" if s.get("calm_exempt") else "")),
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
    return _note("\n".join(lines))


def render_review(
    llm_text: str,
    result: dict,
    model: str,
    genre: str = "",
) -> str:
    head = [
        f"# 编辑X口径审稿｜{result.get('title') or '未命名稿件'}",
        "",
        f"- 日期：{date.today().isoformat()}",
        f"- 模型：{model}",
    ]
    if genre:
        head.append(f"- 分类：{genre}")
    head += [
        f"- 机器粗评分：{result['score']} / 100（{result['level']}）",
        "",
        "> 本报告由「编辑X口径审稿 Agent」生成。它模拟一套自建的编辑审稿口径，"
        "不对应任何真实编辑，也不代表阅文/起点。引用口径处只标编号（V1–V27）。",
        "",
        "---",
        "",
    ]

    extra = ""
    if result.get("chapters"):
        extra = "## 章节结构\n\n| 章 | 字数 | 单章分 | 钩子 | 设定密度 | 对手 | 主角输过 |\n|---|---|---|---|---|---|---|\n"
        for r in result["chapters"]:
            extra += (
                f"| {r['title']} | {r['chars']} | {r['score']} | {r['hook']} | "
                f"{r['setting_density']:.0%} | {'有' if r['rival'] else '无'} | "
                f"{'是' if r['loses'] else '否'} |\n"
            )
        extra += "\n---\n\n"

    return _note("\n".join(head) + extra + llm_text.strip())


def render_chapters(result: dict) -> str:
    g = result["global"]
    lines = [
        f"# 多章体检｜{result.get('title') or '未命名稿件'}",
        "",
        f"- 机器粗评分：**{result['score']} / 100**（{result['level']}）",
        f"- 章数：{g['count']}，总字数：{g['total_chars']}",
        f"- 钩子分布：{'、'.join(f'{k}×{v}' for k, v in g['hook_counts'].items())}",
        "",
        "## 章节表",
        "",
        "| 章 | 字数 | 单章分 | 钩子 | 设定密度 | 对话 | 对手 | 主角输过 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in result["chapters"]:
        lines.append(
            f"| {r['title']} | {r['chars']} | {r['score']} | {r['hook']} | "
            f"{r['setting_density']:.0%} | {r['dialogue_ratio']:.0%} | "
            f"{'有' if r['rival'] else '无'} | {'是' if r['loses'] else '否'} |"
        )

    lines += ["", "## 全局问题", ""]
    if not result["findings"]:
        lines.append("三章之间没有检出结构性问题。逐章毛病请用单章体检再跑一遍。")
    for f in result["findings"]:
        lines += [
            f"### [{SEV[f['severity']]}] {f['title']}",
            "",
            f"- 证据：{f['evidence']}",
            f"- 为什么：{f['why']}",
            f"- 改法：{f['fix']}",
            "",
        ]
    return _note("\n".join(lines))


def render_benchmark(cmp: dict, title: str = "", genre: str = "") -> str:
    mine = cmp["mine"]
    med = cmp["medians"]
    conflict = f"{mine['conflict_ratio']:.0%}" if mine["conflict_ratio"] is not None else "未检出"
    lines = [
        f"# 样本对标｜{title or '未命名稿件'}" + (f"（{genre}）" if genre else ""),
        "",
        f"- 本稿：{mine['chars']} 字，{mine['score']} 分，钩子「{mine['hook']}」，"
        f"设定密度 {mine['setting_density']:.0%}，对话 {mine['dialogue_ratio']:.0%}",
        f"- 冲突位置：{conflict}",
        "",
        "## 逐篇对照",
        "",
        "| 样本 | 字数 | 分 | 钩子 | 设定密度 | 对话 | 冲突位置 | 开头有人 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in cmp["samples"]:
        pos = f"{r['conflict_ratio']:.0%}" if r["conflict_ratio"] is not None else "未检出"
        lines.append(
            f"| {r['name']} | {r['chars']} | {r['score']} | {r['hook']} | "
            f"{r['setting_density']:.0%} | {r['dialogue_ratio']:.0%} | {pos} | "
            f"{'是' if r['has_person'] else '否'} |"
        )

    lines += [
        "",
        "## 中位数",
        "",
        f"- 设定密度：{med['setting_density']:.0%}" if med["setting_density"] is not None else "- 设定密度：无",
        f"- 对话占比：{med['dialogue_ratio']:.0%}" if med["dialogue_ratio"] is not None else "- 对话占比：无",
        f"- 冲突位置：{med['conflict_ratio']:.0%}" if med["conflict_ratio"] is not None else "- 冲突位置：无",
        "",
        "## 差异",
        "",
    ]
    if not cmp["findings"]:
        lines.append("没有明显差异。别急着高兴，样本可能选得太弱。")
    for f in cmp["findings"]:
        lines += [
            f"### [{SEV[f['severity']]}] {f['title']}",
            "",
            f"- 证据：{f['evidence']}",
            f"- 为什么：{f['why']}",
            f"- 改法：{f['fix']}",
            "",
        ]
    lines += [
        "---",
        "",
        "> 样本是你自己放进目录的同类开篇，只在本机分析，不上传、不抓站。",
        "> 对照结果只说明「你和同类不一样」，不说明「你错」——但差异越大，越要知道自己为什么这么写。",
    ]
    return _note("\n".join(lines))


def render_json(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
