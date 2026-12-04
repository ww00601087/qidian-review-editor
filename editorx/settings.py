"""读取写作项目里的设定文件：大纲、粗纲、细纲、框架、人设、基础设定。

只读不改。用途只有一个：审稿前先知道「这本书是什么设定、主角是不是冷静型」，
再去看章节。设定不能救戏，但能避免把「设定如此」判成「写坏了」。

约定目录（任一存在即可）：
    <项目>/_设定/
    <项目>/设定/
    <项目>/设定集/
    <项目>/bible/
另外项目根目录下文件名含「大纲/粗纲/细纲/框架/人设/设定/世界观/人物」的 md、txt 也会被读到。
"""

from __future__ import annotations

from pathlib import Path

DIRS = ("_设定", "设定", "设定集", "bible")
KEYWORDS = ("大纲", "粗纲", "细纲", "框架", "人设", "设定", "世界观", "人物", "基础", "outline")


def discover(project: str | Path) -> list[Path]:
    project = Path(project)
    if not project.exists():
        return []

    found: list[Path] = []
    seen: set[str] = set()

    def add(p: Path) -> None:
        key = str(p.resolve()).lower()
        if key not in seen and p.is_file():
            seen.add(key)
            found.append(p)

    for name in DIRS:
        d = project / name
        if d.is_dir():
            for p in sorted(d.rglob("*.md")):
                add(p)
            for p in sorted(d.rglob("*.txt")):
                add(p)

    for p in sorted(project.glob("*.md")):
        if any(k in p.stem for k in KEYWORDS):
            add(p)
    for p in sorted(project.glob("*.txt")):
        if any(k in p.stem for k in KEYWORDS):
            add(p)

    return found


def load(files: list[Path], limit: int = 12000) -> str:
    """把设定文件拼成一段上下文，超长截断（先读大纲、先读人设）。"""
    parts: list[str] = []
    used = 0
    for p in files:
        try:
            text = p.read_text(encoding="utf-8-sig", errors="ignore").strip()
        except OSError:
            continue
        if not text:
            continue
        piece = f"### {p.name}\n{text}"
        if used + len(piece) > limit:
            piece = piece[: max(0, limit - used)]
        parts.append(piece)
        used += len(piece)
        if used >= limit:
            break
    return "\n\n".join(parts)
