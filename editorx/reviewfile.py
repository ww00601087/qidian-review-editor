"""把审稿落成写作项目里的独立文件。

设计约束：
- 只写审稿文件，绝不改正文。
- 审稿文件放 `<项目>/_审稿/`，每章一个，多章另有 `00_汇总.md`。
- 文件带 front matter，方便别的脚本读取（findings / score / chapter）。
- 每次重审覆盖主文件，旧版进 `_审稿/_history/`，并生成「与上一版对比」。
- 作者的「改稿回执」会被回读：标了已改但复检仍在的，单独列出来。
"""

from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from .heuristics import analyze
from .chapters import analyze_chapters, split_chapters
from .settings import load as load_settings
from .scorecard import render_scorecard, score_text

BOX = "☐"
STATUS_KEYS = ("已改", "不修", "未改")


def _clean(text: str, limit: int = 14) -> str:
    text = re.sub(r"[\\/:*?\"<>|\s]", "", text or "")
    return text[:limit] or "未命名"


def _chapter_name(index: int, chapter_title: str, single: bool, stem: str) -> str:
    if single:
        return f"{_clean(stem, 18)}_审稿.md"
    return f"第{index:03d}章_审稿.md"


def _rel(path: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(path, base)).as_posix()
    except ValueError:
        return path.as_posix()


def read_previous(path: Path) -> dict:
    """从旧审稿里读 score、findings、回执状态。"""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    out: dict = {"path": path, "score": None, "ids": [], "receipts": {}}

    m = re.search(r"^score:\s*(\d+)", text, re.M)
    if m:
        out["score"] = int(m.group(1))
    m = re.search(r"^findings:\s*(.+)$", text, re.M)
    if m:
        raw = m.group(1).strip()
        out["ids"] = [x.strip() for x in raw.split(",") if x.strip()]

    # 回执表：| R05 | 已改 | ... |
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and re.fullmatch(r"[A-Z]\d{2}", cells[0]):
            for k in STATUS_KEYS:
                if cells[1].startswith(k):
                    out["receipts"][cells[0]] = k
                    break
    return out


def _receipt_table(findings: list[dict], prev_receipts: dict) -> str:
    rows = [
        "| ID | 改没改 | 改了什么（一句话） | 自查 |",
        "|---|---|---|---|",
    ]
    for f in findings:
        mark = prev_receipts.get(f["id"], "")
        rows.append(f"| {f['id']} | {mark or '未填'} |  |  |")
    return "\n".join(rows)


def _stat_table(stats: dict) -> str:
    rows = [
        "| 项 | 值 |",
        "|---|---|",
        f"| 字数 | {stats.get('chars', 0)} 字 |",
        f"| 段落 | {stats.get('paragraphs', 0)} 段，最长 {stats.get('longest_paragraph', 0)} 字 |",
        f"| 对话占比 | {stats.get('dialogue_ratio', 0):.0%} |",
        f"| 设定密度（开头30%） | {stats.get('setting_density', 0):.0%} |",
        f"| AI 高频词 | {stats.get('ai_hits', 0)} 次 |",
        f"| 对称句式 | {stats.get('parallel_hits', 0)} 处 |",
        f"| 破折号 | 每千字 {stats.get('dash_per_k', 0):.1f} 次 |",
        f"| 提示语/空转句 | {stats.get('prompt_colon_hits', 0)} 处 |",
        f"| 对话语气词 | 每百字 {stats.get('tone_per_100', 0):.1f} 个（{stats.get('dialogue_paragraphs', 0)} 段） |",
        f"| 伪精确量词 | 每千字 {stats.get('fake_precision_per_k', 0):.1f} 处 |",
        f"| 「的」密度 | 每百字 {stats.get('de_per_100', 0):.1f} 个 |",
        f"| 语气标签 | 每千字 {stats.get('tone_label_per_k', 0):.1f} 处 |",
        f"| 生理反应 / 冷静类词 | {stats.get('body_reaction_hits', 0)} 处 / {stats.get('calm_hits', 0)} 处"
        + ("（设定已声明冷静，豁免）" if stats.get("calm_exempt") else "") + " |",
        f"| 句长波动 | CV {stats.get('sentence_cv', 0):.2f} |",
        f"| 章末钩子 | {stats.get('hook_note') or '有'} |",
    ]
    return "\n".join(rows)


def _verdict(result: dict) -> str:
    highs = [f for f in result["findings"] if f["severity"] == "high"]
    if highs:
        return f"先改 {len(highs)} 个高优先级问题，改完再投。"
    if result["score"] < 50:
        return "没有硬伤，但开篇效率不够，建议按清单逐条改一遍再投。"
    return "机器层面没有拦路问题，可以投；最终仍以编辑判断为准。"


def build_doc(
    result: dict,
    draft_link: str,
    title: str,
    genre: str,
    model_text: str = "",
    model_label: str = "machine-only",
    prev: dict | None = None,
    chapter: str = "",
    now: datetime | None = None,
    project: str = "",
    settings_list: list[str] | None = None,
    scorecard: dict | None = None,
) -> str:
    now = now or datetime.now()
    findings = result["findings"]
    ids = [f["id"] for f in findings]
    prev = prev or {}
    prev_ids = set(prev.get("ids", []))
    cur_ids = set(ids)
    receipts = prev.get("receipts", {})

    front = [
        "---",
        f"chapter: {chapter or '单章'}",
        f"draft: {draft_link}",
        f"title: {title}",
        f"genre: {genre}",
        f"score: {result['score']}",
        f"level: {result['level']}",
        f"generated: {now.strftime('%Y-%m-%dT%H:%M:%S')}",
        f"findings: {','.join(ids)}",
        f"model: {model_label}",
        "---",
        "",
    ]

    body = [
        f"# 审稿单｜{chapter or title or '未命名稿件'}",
        "",
        f"> 由 editorx 生成（{now.strftime('%Y-%m-%d %H:%M')}）。本文件只记录审稿，不改正文。",
        "> 作者在「改稿回执」里填状态；下次重审会自动对比，标了已改但问题仍在的会单独列出来。",
        "",
        "## 一、结论",
        "",
        f"- 机器粗评分：**{result['score']} / 100**（{result['level']}）",
        f"- 命中问题：{len(findings)} 项（高 {sum(1 for f in findings if f['severity']=='high')} / "
        f"中 {sum(1 for f in findings if f['severity']=='mid')} / "
        f"低 {sum(1 for f in findings if f['severity']=='low')}）",
        f"- 现在能不能投：{_verdict(result)}",
        "",
    ]
    settings_list = settings_list or []
    body += ["## 二、先读的设定", ""]
    if settings_list:
        body.append("审稿前已读以下文件，人设、题材、主线以这些为准：")
        body.append("")
        body += [f"- `{s}`" for s in settings_list]
    else:
        body.append("项目里没有找到设定文件（`_设定/`、大纲、人设、框架等）。若主角本就是冷静型，把人设放进去，`R26` 会自动豁免。")
    body += [
        "",
        "## 三、机器统计",
        "",
        _stat_table(result["stats"]),
        "",
    ]
    body += ["## 四、评分卡", ""]
    body.append(render_scorecard(scorecard) if scorecard else "（未计算）")
    body += [
        "",
        "## 五、问题清单",
        "",
    ]

    if findings:
        body += [
            "| ID | 级别 | 问题 | 证据 | 改法 | 状态 |",
            "|---|---|---|---|---|---|",
        ]
        sev = {"high": "高", "mid": "中", "low": "低"}
        for f in findings:
            ev = f["evidence"].replace("|", "／")
            fx = f["fix"].replace("|", "／")
            body.append(
                f"| {f['id']} | {sev[f['severity']]} | {f['title']} | {ev} | {fx} | {BOX} |"
            )
    else:
        body.append("没有命中机器可检的形式问题。故事好不好看，机器看不出来。")

    body += ["", "## 六、编辑意见", ""]
    if model_text.strip():
        body.append(model_text.strip())
    else:
        body.append("（本次只跑机器体检，未调用模型。要看完整审稿：`python -m editorx audit 稿件.md --llm`）")

    body += [
        "",
        "## 七、改稿回执（作者填）",
        "",
        "状态填「已改」「不修」「未改」。标了已改但复检仍在的，会在下一版对比里点出来。",
        "",
        _receipt_table(findings, receipts),
        "",
        "## 八、与上一版对比",
        "",
    ]

    if not prev:
        body.append("这是第一版审稿，没有可对比的旧版。")
    else:
        old_score = prev.get("score")
        body.append(f"- 分数：{old_score if old_score is not None else '未知'} → {result['score']}")
        gone = sorted(prev_ids - cur_ids)
        kept = sorted(prev_ids & cur_ids)
        new = sorted(cur_ids - prev_ids)
        regressed = [i for i in kept if receipts.get(i) == "已改"]

        body.append(f"- 已消失：{'、'.join(gone) if gone else '无'}")
        body.append(f"- 仍存在：{'、'.join(kept) if kept else '无'}")
        body.append(f"- 新增：{'、'.join(new) if new else '无'}")
        if regressed:
            body.append(f"- **回执说已改、复检仍在**：{'、'.join(regressed)} —— 要么没改到点上，要么改法不对。")
        body.append("- 上一版：已归档到 `_history/`")

    body += [
        "",
        "---",
        "",
        f"稿件位置：`{draft_link}`　审稿目录：`{project or '_审稿'}`",
        "",
        "> 以上仅供参考，如果和你的意向违背，就当我抽风了。",
        "",
    ]
    return "\n".join(front + body)


def _archive(out_path: Path, history_dir: Path, now: datetime) -> None:
    if not out_path.exists():
        return
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(out_path, history_dir / f"{out_path.stem}_{stamp}.md")


def audit_draft(
    draft_path: Path,
    project_dir: Path | None = None,
    out_dir: Path | None = None,
    title: str = "",
    genre: str = "",
    model_text: str = "",
    model_label: str = "machine-only",
    settings_files: list[Path] | None = None,
) -> list[Path]:
    """写审稿文件，返回写入的路径列表。"""
    draft_path = Path(draft_path).resolve()
    if not draft_path.exists():
        raise FileNotFoundError(f"找不到稿件：{draft_path}")

    settings_files = [Path(p) for p in (settings_files or [])]
    setting_text = load_settings(settings_files) if settings_files else ""

    project = Path(project_dir).resolve() if project_dir else draft_path.parent
    target = Path(out_dir).resolve() if out_dir else project / "_审稿"
    target.mkdir(parents=True, exist_ok=True)
    history = target / "_history"

    text = draft_path.read_text(encoding="utf-8-sig")
    now = datetime.now()
    chapters = split_chapters(text)
    lens = [len(re.findall(r"[\u4e00-\u9fff]", ch["text"])) for ch in chapters]
    written: list[Path] = []

    if len(chapters) == 1:
        result = analyze(text, title=title, genre=genre, setting_text=setting_text)
        sc = score_text(text)
        name = _chapter_name(1, "", True, draft_path.stem)
        out_path = target / name
        prev = read_previous(out_path)
        _archive(out_path, history, now)
        doc = build_doc(
            result,
            draft_link=_rel(draft_path, target),
            title=title,
            genre=genre,
            model_text=model_text,
            model_label=model_label,
            prev=prev,
            chapter="",
            now=now,
            project=_rel(target, project) or "_审稿",
            settings_list=[p.name for p in settings_files],
            scorecard=sc,
        )
        out_path.write_text(doc, encoding="utf-8")
        written.append(out_path)
        return written

    # 多章：每章一份 + 汇总
    for ch in chapters:
        result = analyze(ch["text"], title=f"{title}·{ch['title']}", genre=genre, setting_text=setting_text)
        sc = score_text(ch["text"], lens)
        out_path = target / _chapter_name(ch["index"], ch["title"], False, draft_path.stem)
        prev = read_previous(out_path)
        _archive(out_path, history, now)
        doc = build_doc(
            result,
            draft_link=_rel(draft_path, target),
            title=title,
            genre=genre,
            model_text="",
            model_label="machine-only",
            prev=prev,
            chapter=ch["title"],
            now=now,
            project=_rel(target, project) or "_审稿",
            settings_list=[p.name for p in settings_files],
            scorecard=sc,
        )
        out_path.write_text(doc, encoding="utf-8")
        written.append(out_path)

    # 汇总
    summary = analyze_chapters(text, title=title, genre=genre)
    rows = [
        "| 章 | 字数 | 单章分 | 钩子 | 设定密度 | 对手 | 主角输过 | 审稿单 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in summary["chapters"]:
        rows.append(
            f"| {r['title']} | {r['chars']} | {r['score']} | {r['hook']} | "
            f"{r['setting_density']:.0%} | {'有' if r['rival'] else '无'} | "
            f"{'是' if r['loses'] else '否'} | "
            f"[{_chapter_name(r['index'], r['title'], False, draft_path.stem)}]({_chapter_name(r['index'], r['title'], False, draft_path.stem)}) |"
        )

    lines = [
        "---",
        f"title: {title}",
        "chapter: 汇总",
        f"score: {summary['score']}",
        f"generated: {now.strftime('%Y-%m-%dT%H:%M:%S')}",
        "---",
        "",
        f"# 审稿汇总｜{title or draft_path.stem}",
        "",
        f"- 机器粗评分：**{summary['score']} / 100**（{summary['level']}）",
        f"- 章数：{summary['global']['count']}，总字数：{summary['global']['total_chars']}",
        "",
        "## 章节表",
        "",
        "\n".join(rows),
        "",
        "## 全局问题",
        "",
    ]
    if summary["findings"]:
        for f in summary["findings"]:
            lines += [f"### {f['title']}（{f['severity']}）", "", f"- 证据：{f['evidence']}", f"- 改法：{f['fix']}", ""]
    else:
        lines.append("三章之间没有检出结构性问题。")
    lines += ["", "各章明细见同目录下 `第XXX章_审稿.md`。", ""]

    summary_path = target / "00_汇总.md"
    _archive(summary_path, history, now)
    summary_path.write_text("\n".join(lines), encoding="utf-8")
    written.append(summary_path)
    return written
