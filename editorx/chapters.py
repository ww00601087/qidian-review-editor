"""多章审稿：切章、逐章体检、全局结构判断。"""

from __future__ import annotations

import re
from statistics import mean

from .heuristics import analyze, split_paragraphs, _clip

CH_PATTERN = re.compile(
    r"^\s*(?:#+\s*)?(第[零一二三四五六七八九十百千0-9]+章(?:\s|：|:)?[^\n]{0,30}|Chapter\s+\d+[^\n]{0,30})$",
    re.M,
)

ANTI_HOOK_WORDS = ["才刚刚开始", "只是开始", "新的篇章", "未完待续", "未来的路还很长"]

HOOK_TYPES = [
    ("总结", ANTI_HOOK_WORDS),
    ("危机", ["死", "杀", "血", "刀", "枪", "追", "逃", "抓", "塌", "爆炸", "敲", "脚步", "电话"]),
    ("揭秘", ["原来", "竟", "照片", "信", "秘密", "真面目", "身份"]),
    ("选择", ["要么", "还是", "选择", "救", "换"]),
    ("反常", ["站起来", "复活", "笑了", "不认识", "开口"]),
    ("承诺", ["三天", "等你", "回来", "取你", "期限"]),
    ("疑问", ["？", "?"]),
]

CONFLICT_WORDS = [
    "打", "骂", "抢", "追", "杀", "摔", "踹", "威胁", "报警", "分手",
    "欠", "债", "抓", "拦", "撞", "喊", "吵", "刀", "枪", "血", "尸",
    "火", "塌", "爆炸", "耳光", "跪下", "滚", "扣", "赔", "罚", "催",
    "丢", "少了", "来不及", "不行",
]

LOSE_PATTERNS = [
    r"被打", r"挨了", r"败给", r"输了", r"被打败", r"跪下", r"吐血",
    r"受伤", r"被抓", r"挡不住", r"认怂", r"没接住",
]
LOSE_RE = re.compile("|".join(LOSE_PATTERNS))

RIVAL_WORDS = ["反派", "对手", "敌人", "冷笑", "盯着他", "拦住", "一脚", "一拳", "枪口", "刀尖"]


def split_chapters(text: str) -> list[dict]:
    """按「第X章」切分；切不出来就当单章。"""
    matches = list(CH_PATTERN.finditer(text))
    if not matches:
        return [{"index": 1, "title": "全文", "text": text.strip()}]

    chapters = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        # 去掉标题行本身，正文从下一行开始
        body_lines = body.split("\n", 1)
        body = body_lines[1].strip() if len(body_lines) > 1 else ""
        chapters.append({
            "index": i + 1,
            "title": m.group(1).strip(),
            "text": body,
        })
    return chapters


def hook_type(text: str) -> str:
    tail = text[-180:]
    for name, words in HOOK_TYPES:
        if any(w in tail for w in words):
            return name
    return "无"


def first_conflict_pos(text: str) -> int | None:
    hits = [text.find(w) for w in CONFLICT_WORDS]
    hits = [p for p in hits if p >= 0]
    return min(hits) if hits else None


def _has_person(text: str) -> bool:
    first = text[:300]
    if re.search(r"我叫|名叫|名字|是(?:个|一个)|先生|小姐|老板|队长|老师|医生|司机", first):
        return True
    # 开头就是「他……」而没有名字，基本可以判定没有具体的人
    return "他" not in first[:40]


def analyze_chapters(text: str, title: str = "", genre: str = "") -> dict:
    chapters = split_chapters(text)
    rows = []
    for ch in chapters:
        r = analyze(ch["text"], title=f"{title}·{ch['title']}", genre=genre)
        rows.append({
            "index": ch["index"],
            "title": ch["title"],
            "chars": r["stats"]["chars"],
            "score": r["score"],
            "level": r["level"],
            "hook": hook_type(ch["text"]),
            "setting_density": r["stats"]["setting_density"],
            "dialogue_ratio": r["stats"]["dialogue_ratio"],
            "ai_hits": r["stats"]["ai_hits"],
            "conflict_pos": first_conflict_pos(ch["text"]),
            "loses": bool(LOSE_RE.search(ch["text"])),
            "rival": any(w in ch["text"] for w in RIVAL_WORDS),
            "has_person": _has_person(ch["text"]),
        })

    findings = []
    if len(rows) >= 2:
        hooks = [r["hook"] for r in rows[:3]]
        for h in set(hooks):
            if h != "无" and hooks.count(h) >= 2:
                findings.append({
                    "id": "G1",
                    "title": "前三章钩子重复",
                    "severity": "mid",
                    "evidence": f"前三章结尾类型：{'、'.join(hooks)}",
                    "why": "同样的断章方式用两次，读者第二次就有预期，钩子失效。",
                    "fix": "换一种收尾：危机换成揭秘，揭秘换成选择。",
                    "group": "hook",
                })
                break

        if not any(r["loses"] for r in rows[:3]):
            findings.append({
                "id": "G2",
                "title": "主角三章没输过",
                "severity": "mid",
                "evidence": "前三章未检出失败/受伤/被压制的描写",
                "why": "主角一路顺，威胁就不成立，读者不会替他紧张。",
                "fix": "让他输一次，付出一个具体代价（钱、人、期限）。",
                "group": "character",
            })

        for i in range(len(rows) - 1):
            if not rows[i]["rival"] and not rows[i + 1]["rival"]:
                findings.append({
                    "id": "G3",
                    "title": "连续两章没有对手",
                    "severity": "mid",
                    "evidence": f"第{rows[i]['index']}、{rows[i + 1]['index']}章未检出对手动作",
                    "why": "没有对手就没有冲突，追读会掉。",
                    "fix": "让对手露面并做成一件事，哪怕只是拦一次路。",
                    "group": "conflict",
                })
                break

        denses = [r["setting_density"] for r in rows[:3]]
        if denses and min(denses) >= 0.20:
            findings.append({
                "id": "G4",
                "title": "每章都在讲设定",
                "severity": "high",
                "evidence": f"前三章设定密度：{'、'.join(f'{d:.0%}' for d in denses)}",
                "why": "设定从头铺到尾，故事没有真正开始。",
                "fix": "挑一章把设定清零，只写人和事。",
                "group": "setting",
            })

        if not all(r["has_person"] for r in rows[:1]):
            findings.append({
                "id": "G5",
                "title": "第一章没有具体的人",
                "severity": "high",
                "evidence": "第一章前 300 字未见姓名或具体身份",
                "why": "读者找不到代入的落脚点。",
                "fix": "第一段给名字、职业、一个正在做的动作。",
                "group": "character",
            })

    # 章长差异
    if len(rows) >= 3:
        char_list = [r["chars"] for r in rows[:3] if r["chars"] > 0]
        if char_list and max(char_list) > min(char_list) * 2:
            findings.append({
                "id": "G6",
                "title": "章节长度忽长忽短",
                "severity": "low",
                "evidence": f"前三章字数：{'、'.join(str(c) for c in char_list)}",
                "why": "节奏不稳，读者会感觉一章水一章赶。",
                "fix": "把每章控制在相近区间，2000–4000 字。",
                "group": "pace",
            })

    avg_score = round(mean([r["score"] for r in rows])) if rows else 0
    penalty = {"high": 6, "mid": 3, "low": 1}
    worst: dict[str, int] = {}
    for f in findings:
        worst[f["group"]] = max(worst.get(f["group"], 0), penalty[f["severity"]])
    score = max(8, min(84, avg_score - sum(worst.values())))

    hook_counts: dict[str, int] = {}
    for r in rows:
        hook_counts[r["hook"]] = hook_counts.get(r["hook"], 0) + 1

    return {
        "title": title,
        "genre": genre,
        "chapters": rows,
        "findings": findings,
        "score": score,
        "level": _level(score),
        "global": {
            "count": len(rows),
            "total_chars": sum(r["chars"] for r in rows),
            "hook_counts": hook_counts,
            "avg_setting_density": round(mean([r["setting_density"] for r in rows]), 2) if rows else 0,
            "avg_dialogue_ratio": round(mean([r["dialogue_ratio"] for r in rows]), 2) if rows else 0,
        },
    }


def _level(score: int) -> str:
    if score < 20:
        return "推翻重写"
    if score < 35:
        return "扑街相"
    if score < 50:
        return "可改"
    if score < 65:
        return "可投"
    return "编辑会找你"


def chapters_brief(result: dict) -> str:
    """给模型看的章节摘要，避免整本塞进去。"""
    lines = ["| 章 | 字数 | 钩子 | 设定密度 | 对话 | 对手 | 主角输过 |", "|---|---|---|---|---|---|---|"]
    for r in result["chapters"]:
        lines.append(
            f"| {r['title']} | {r['chars']} | {r['hook']} | {r['setting_density']:.0%} | "
            f"{r['dialogue_ratio']:.0%} | {'有' if r['rival'] else '无'} | {'是' if r['loses'] else '否'} |"
        )
    return "\n".join(lines)
