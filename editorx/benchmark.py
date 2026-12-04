"""本地样本对标：拿你自己的同类开篇做参照，不抓站、不联网。

用法：把 2–10 篇同类开篇（txt/md）放进 benchmarks/<分类>/，然后
    python -m editorx benchmark draft.md --genre 都市 --dir benchmarks/都市
样本只在本机读，不会上传；也不要把别人的正文提交到公开仓库。
"""

from __future__ import annotations

from pathlib import Path
from statistics import median

from .chapters import first_conflict_pos, hook_type, _has_person
from .heuristics import analyze

SUPPORTED = {".md", ".txt"}


def load_samples(directory: str | Path, limit: int = 12) -> list[dict]:
    d = Path(directory)
    if not d.exists():
        raise FileNotFoundError(f"样本目录不存在：{d}")
    files = sorted([p for p in d.iterdir() if p.suffix.lower() in SUPPORTED and p.is_file()])
    if not files:
        raise FileNotFoundError(f"目录里没有 .md/.txt：{d}")
    out = []
    for p in files[:limit]:
        text = p.read_text(encoding="utf-8-sig")
        out.append({"name": p.stem, "text": text})
    return out


def profile(text: str) -> dict:
    r = analyze(text)
    full = max(1, len(text))
    pos = first_conflict_pos(text)
    return {
        "chars": r["stats"]["chars"],
        "score": r["score"],
        "hook": hook_type(text),
        "setting_density": r["stats"]["setting_density"],
        "dialogue_ratio": r["stats"]["dialogue_ratio"],
        "ai_hits": r["stats"]["ai_hits"],
        "conflict_ratio": round(pos / full, 3) if pos is not None else None,
        "has_person": _has_person(text),
    }


def compare(draft_text: str, samples: list[dict]) -> dict:
    mine = profile(draft_text)
    rows = []
    for s in samples:
        p = profile(s["text"])
        rows.append({"name": s["name"], **p})

    def med(key: str) -> float | None:
        vals = [r[key] for r in rows if r[key] is not None]
        return median(vals) if vals else None

    med_setting = med("setting_density")
    med_dialogue = med("dialogue_ratio")
    med_conflict = med("conflict_ratio")

    findings = []
    if med_setting is not None and mine["setting_density"] > max(0.15, med_setting * 1.5):
        findings.append({
            "id": "B1",
            "title": "设定密度明显高于样本",
            "severity": "high",
            "evidence": f"本稿 {mine['setting_density']:.0%}，样本中位数 {med_setting:.0%}",
            "why": "同类开篇没你这么爱讲设定，说明读者不是靠设定留下来的。",
            "fix": "对照样本的第一段，看人家先给人还是先给规则。",
        })
    if med_conflict is not None and mine["conflict_ratio"] is not None:
        if mine["conflict_ratio"] > med_conflict + 0.08:
            findings.append({
                "id": "B2",
                "title": "冲突出现得比样本晚",
                "severity": "mid",
                "evidence": f"本稿在全文 {mine['conflict_ratio']:.0%} 处出现第一个冲突，样本中位数 {med_conflict:.0%}",
                "why": "同类作品更早出事，读者已经被养刁了。",
                "fix": "把第一个冲突往前挪，别等铺垫完。",
            })
    if med_dialogue is not None and mine["dialogue_ratio"] < med_dialogue * 0.5 and med_dialogue > 0.2:
        findings.append({
            "id": "B3",
            "title": "对话占比远低于样本",
            "severity": "low",
            "evidence": f"本稿 {mine['dialogue_ratio']:.0%}，样本中位数 {med_dialogue:.0%}",
            "why": "同类开篇靠对话带关系和冲突，你全靠叙述。",
            "fix": "加一场有目的的对话，别加闲聊。",
        })
    if not mine["has_person"]:
        findings.append({
            "id": "B4",
            "title": "第一段没有具体的人",
            "severity": "high",
            "evidence": "前 300 字未见姓名或具体身份",
            "why": "样本开篇基本都先给一个能站住的人。",
            "fix": "第一段给名字、职业、动作。",
        })

    return {
        "mine": mine,
        "samples": rows,
        "medians": {
            "setting_density": med_setting,
            "dialogue_ratio": med_dialogue,
            "conflict_ratio": med_conflict,
            "chars": med("chars"),
        },
        "findings": findings,
    }
