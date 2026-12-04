"""命令行入口。

用法：
    python -m editorx rules examples/sample-draft.md
    python -m editorx chapters examples/sample-3chapters.md
    python -m editorx review examples/sample-3chapters.md --title 我在末世开超市
    python -m editorx benchmark draft.md --dir benchmarks/都市 --genre 都市
    python -m editorx prompt examples/sample-draft.md --lean
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .benchmark import compare, load_samples
from .chapters import analyze_chapters, chapters_brief, split_chapters
from .heuristics import analyze
from .llm import LLMError, chat, config_from_env
from .prompt import build_system, build_user
from .reviewfile import audit_draft
from .scorecard import render_scorecard, score_text
from .settings import discover as discover_settings
from .settings import load as load_settings
from .report import render_benchmark, render_chapters, render_json, render_machine, render_review


def _read_draft(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"找不到文件：{path}")
    return p.read_text(encoding="utf-8-sig")


def _write(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"已写入：{out}")
    else:
        print(text)


def _is_multi(draft: str) -> bool:
    return len(split_chapters(draft)) > 1


def _machine(draft: str, title: str, genre: str) -> dict:
    if _is_multi(draft):
        return analyze_chapters(draft, title=title, genre=genre)
    return analyze(draft, title=title, genre=genre)


def cmd_rules(args) -> None:
    draft = _read_draft(args.draft)
    result = _machine(draft, args.title, args.genre)
    text = render_json(result) if args.json else render_machine(result)
    _write(text, args.out)


def cmd_chapters(args) -> None:
    draft = _read_draft(args.draft)
    result = analyze_chapters(draft, title=args.title, genre=args.genre)
    text = render_json(result) if args.json else render_chapters(result)
    _write(text, args.out)


def cmd_benchmark(args) -> None:
    draft = _read_draft(args.draft)
    try:
        samples = load_samples(args.dir)
    except FileNotFoundError as e:
        raise SystemExit(str(e))
    cmp = compare(draft, samples)
    _write(render_benchmark(cmp, title=args.title, genre=args.genre), args.out)


def cmd_score(args) -> None:
    draft = _read_draft(args.draft)
    chapters = split_chapters(draft)
    lens = [sum(1 for ch in c["text"] if "\u4e00" <= ch <= "\u9fff") for c in chapters]
    result = score_text(draft, lens if len(lens) > 1 else None)
    _write(render_scorecard(result), args.out)


def cmd_prompt(args) -> None:
    draft = _read_draft(args.draft)
    result = _machine(draft, args.title, args.genre)
    system = build_system(lean=args.lean)
    brief = chapters_brief(result) if result.get("chapters") else ""
    user = build_user(draft, title=args.title, genre=args.genre, machine=result, chapters_brief=brief)
    text = (
        "# 使用方法：把下面两段分别粘到「system」和「user」，任意模型都能跑。\n\n"
        "## SYSTEM\n\n" + system + "\n\n## USER\n\n" + user + "\n"
    )
    _write(text, args.out)


def cmd_review(args) -> None:
    draft = _read_draft(args.draft)
    result = _machine(draft, args.title, args.genre)
    multi = bool(result.get("chapters"))

    if args.prompt_only or not (args.api_key or config_from_env()["api_key"]):
        if not args.prompt_only:
            print("[提示] 没有检测到 OPENAI_API_KEY，先输出机器体检。", file=sys.stderr)
            print("[提示] 要看完整审稿：设置 API Key，或加 --prompt-only 自己粘到模型。\n", file=sys.stderr)
        _write(render_chapters(result) if multi else render_machine(result), args.out)
        return

    cfg = config_from_env()
    model = args.model or cfg["model"]
    base_url = args.base_url or cfg["base_url"]
    api_key = args.api_key or cfg["api_key"]

    brief = chapters_brief(result) if multi else ""
    messages = [
        {"role": "system", "content": build_system(lean=args.lean)},
        {"role": "user", "content": build_user(draft, args.title, args.genre, result, brief)},
    ]
    try:
        text = chat(
            messages,
            model=model,
            base_url=base_url,
            api_key=api_key,
            temperature=args.temperature,
        )
    except LLMError as e:
        print(f"[错误] {e}", file=sys.stderr)
        print("已退回机器体检报告：\n", file=sys.stderr)
        _write(render_chapters(result) if multi else render_machine(result), args.out)
        raise SystemExit(2)

    _write(render_review(text, result, model, args.genre), args.out)


def cmd_audit(args) -> None:
    if args.draft == "-":
        raise SystemExit("audit 需要真实文件路径，不能从 stdin 读")
    draft_path = Path(args.draft)
    if not draft_path.exists():
        raise SystemExit(f"找不到文件：{args.draft}")

    text = draft_path.read_text(encoding="utf-8-sig")
    multi = _is_multi(text)
    model_text = ""
    model_label = "machine-only"

    project = Path(args.project) if args.project else draft_path.parent
    settings_files: list[Path] = []
    if args.settings:
        for item in args.settings:
            p = Path(item)
            if p.is_dir():
                settings_files += discover_settings(p)
            elif p.exists():
                settings_files.append(p)
            else:
                print(f"[提示] 找不到设定：{item}", file=sys.stderr)
    else:
        settings_files = discover_settings(project)
    setting_text = load_settings(settings_files) if settings_files else ""

    if args.llm:
        if multi:
            print("[提示] 多章暂不调用模型，先落盘逐章机器审稿；单章加 --llm 才有编辑意见。", file=sys.stderr)
        else:
            cfg = config_from_env()
            api_key = args.api_key or cfg["api_key"]
            if not api_key:
                print("[提示] 没有 API Key，本次只写机器审稿。", file=sys.stderr)
            else:
                result = analyze(text, title=args.title, genre=args.genre, setting_text=setting_text)
                user = build_user(text, args.title, args.genre, result)
                if setting_text:
                    user = "## 项目设定（先读，再判稿）\n\n" + setting_text + "\n\n---\n\n" + user
                messages = [
                    {"role": "system", "content": build_system(lean=args.lean)},
                    {"role": "user", "content": user},
                ]
                try:
                    model_text = chat(
                        messages,
                        model=args.model or cfg["model"],
                        base_url=args.base_url or cfg["base_url"],
                        api_key=api_key,
                        temperature=args.temperature,
                    )
                    model_label = args.model or cfg["model"]
                except LLMError as e:
                    print(f"[错误] {e}，本次只写机器审稿。", file=sys.stderr)

    paths = audit_draft(
        draft_path,
        project_dir=Path(args.project) if args.project else None,
        out_dir=Path(args.out_dir) if args.out_dir else None,
        title=args.title,
        genre=args.genre,
        model_text=model_text,
        model_label=model_label,
        settings_files=settings_files,
    )
    for p in paths:
        print(f"已写入：{p}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="editorx",
        description="编辑X口径审稿 Agent：网文开篇体检与审稿报告（非官方）。",
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("draft", help="稿件路径，或 - 从标准输入读")
        sp.add_argument("--title", default="", help="书名")
        sp.add_argument("--genre", default="", help="分类，如 都市 / 玄幻 / 历史")
        sp.add_argument("--out", default=None, help="写入文件而不是打印")

    sp = sub.add_parser("rules", help="单章机器体检")
    common(sp)
    sp.add_argument("--json", action="store_true", help="输出 JSON")
    sp.set_defaults(func=cmd_rules)

    sp = sub.add_parser("chapters", help="多章结构体检（前三章）")
    common(sp)
    sp.add_argument("--json", action="store_true", help="输出 JSON")
    sp.set_defaults(func=cmd_chapters)

    sp = sub.add_parser("benchmark", help="和本地同类开篇样本对标")
    common(sp)
    sp.add_argument("--dir", required=True, help="样本目录，如 benchmarks/都市")
    sp.set_defaults(func=cmd_benchmark)

    sp = sub.add_parser("review", help="机器体检 + 模型审稿")
    common(sp)
    sp.add_argument("--model", default=None)
    sp.add_argument("--base-url", default=None)
    sp.add_argument("--api-key", default=None)
    sp.add_argument("--temperature", type=float, default=0.3)
    sp.add_argument("--lean", action="store_true", help="只带核心知识，省 token")
    sp.add_argument("--prompt-only", action="store_true", help="只出机器体检，不调模型")
    sp.set_defaults(func=cmd_review)

    sp = sub.add_parser("audit", help="把审稿写成写作项目里的独立文件（不改正文）")
    common(sp)
    sp.add_argument("--project", default=None, help="写作项目根目录，默认稿件所在目录")
    sp.add_argument("--out-dir", default=None, help="审稿目录，默认 <project>/_审稿")
    sp.add_argument("--settings", action="append", default=None,
                    help="设定文件或目录（大纲/人设/框架），可重复；默认自动发现 <project>/_设定 等")
    sp.add_argument("--llm", action="store_true", help="单章时额外调用模型写编辑意见")
    sp.add_argument("--model", default=None)
    sp.add_argument("--base-url", default=None)
    sp.add_argument("--api-key", default=None)
    sp.add_argument("--temperature", type=float, default=0.3)
    sp.add_argument("--lean", action="store_true")
    sp.set_defaults(func=cmd_audit)

    sp = sub.add_parser("score", help="百分制多维评分卡（逐项打分 + 平均总分 + 档位）")
    common(sp)
    sp.set_defaults(func=cmd_score)

    sp = sub.add_parser("prompt", help="导出可直接粘贴的 system/user 提示词")
    common(sp)
    sp.add_argument("--lean", action="store_true")
    sp.set_defaults(func=cmd_prompt)

    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
