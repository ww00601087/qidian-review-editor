"""机器体检：不依赖大模型，先把能数出来的东西数清楚。

这里的所有检查都是启发式的，只用来定位问题，不替代编辑判断。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict, field

# 设定/系统类词：出现在开头比例过高，说明在讲设定而不是讲故事
SETTING_WORDS = [
    "系统", "面板", "属性", "境界", "等级", "技能", "任务", "副本", "签到",
    "金手指", "设定", "规则", "世界观", "气运", "修为", "功法", "血脉",
    "进化", "模拟器", "积分", "兑换", "抽奖", "天赋", "词条",
]

# 抽象大词：开篇大量出现，通常是「写梦里的故事」
ABSTRACT_WORDS = [
    "大道", "天道", "因果", "维度", "虚空", "混沌", "上古", "万年前",
    "诸天", "纪元", "法则", "命运", "轮回", "宿命", "意志", "概念",
]

# AI 味高频词
AI_WORDS = [
    "然而", "值得一提的是", "总的来说", "总而言之", "仿佛", "不禁",
    "缓缓", "微微", "嘴角勾起", "眼中闪过", "宛如", "仿若", "若有所思",
    "意味深长", "不易察觉", "肉眼可见", "与此同时", "毫无疑问",
]

# 强钩子：结尾出现这些，才可能让人点下一章
HOOK_WORDS = [
    "？", "?", "！", "!", "突然", "忽然", "竟", "倒计时",
    "死", "杀", "血", "推开门", "推门", "电话响", "脚步声", "敲",
    "没想到", "原来", "背叛", "跪下", "抢", "追上来", "喊", "拦住",
    "车门", "刀", "人影", "站起来", "响起",
]

# 反钩子：这些是总结式结尾，越像越糟
ANTI_HOOK = [
    "才刚刚开始", "只是开始", "一切都才", "新的篇章", "未完待续",
    "他知道，这一切", "未来的路还很长", "故事，才刚刚",
]

EXPLAIN_PATTERNS = [
    r"所谓",
    r"也就是说",
    r"这个世界(?:可以)?分(?:为|成)",
    r"按照(?:设定|规则|惯例)",
    r"简单来说",
    r"换句话说",
]

PARALLEL_PATTERNS = [
    r"不[^，。！？\n]{1,8}，不[^，。！？\n]{1,8}",
    r"没有[^，。！？\n]{1,8}，没有[^，。！？\n]{1,8}",
    r"没有[^，。！？\n]{1,8}，也没有[^，。！？\n]{1,8}",
]

VOLUME_PATTERN = r"(第[一二三四五六七八九十0-9]+卷|楔子|序章|序言)"

HANZI = re.compile(r"[\u4e00-\u9fff]")


@dataclass
class Finding:
    id: str
    title: str
    severity: str          # high / mid / low
    evidence: str
    why: str
    fix: str
    group: str = ""        # 同一维度只扣一次分

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Stats:
    chars: int = 0
    total_chars: int = 0
    paragraphs: int = 0
    longest_paragraph: int = 0
    dialogue_ratio: float = 0.0
    setting_density: float = 0.0
    abstract_hits: int = 0
    ai_hits: int = 0
    parallel_hits: int = 0
    explain_hits: int = 0
    hook_words: list[str] = field(default_factory=list)
    hook_note: str = ""
    avg_sentence_len: float = 0.0


def count_hanzi(text: str) -> int:
    return len(HANZI.findall(text))


def split_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n+", text) if p.strip()]


def _clip(s: str, n: int = 40) -> str:
    s = s.strip().replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def _find_first(paragraphs: list[str], words: list[str]) -> tuple[str, str]:
    for p in paragraphs:
        for w in words:
            if w in p:
                return w, p
    return "", ""


def _count_lines_with(paragraphs: list[str], words: list[str]) -> int:
    return sum(1 for p in paragraphs if any(w in p for w in words))


def _head(text: str, ratio: float) -> str:
    return text[: max(1, int(len(text) * ratio))]


def _first_explain_match(text: str) -> str:
    for pat in EXPLAIN_PATTERNS:
        m = re.search(pat, text)
        if m:
            return m.group(0)
    return ""


def _hook_status(text: str) -> tuple[bool, str]:
    tail = text[-160:]
    for a in ANTI_HOOK:
        if a in tail:
            return False, a
    for w in HOOK_WORDS:
        if w in tail:
            return True, w
    return False, ""


def analyze(text: str, title: str = "", genre: str = "") -> dict:
    """返回 {stats, findings, score, level}。"""
    paragraphs = split_paragraphs(text)
    stats = Stats()
    stats.chars = count_hanzi(text)
    stats.total_chars = len(text)
    stats.paragraphs = len(paragraphs)
    stats.longest_paragraph = max((len(p) for p in paragraphs), default=0)

    if paragraphs:
        marks = ('"', "“", "”", "「", "」", "『", "』")
        dlg = sum(1 for p in paragraphs if any(m in p for m in marks))
        stats.dialogue_ratio = round(dlg / len(paragraphs), 2)

    head = _head(text, 0.30)
    head_paras = split_paragraphs(head)
    if head_paras:
        stats.setting_density = round(
            _count_lines_with(head_paras, SETTING_WORDS) / len(head_paras), 2
        )
    stats.abstract_hits = sum(text.count(w) for w in ABSTRACT_WORDS)
    stats.ai_hits = sum(text.count(w) for w in AI_WORDS)
    stats.parallel_hits = sum(len(re.findall(p, text)) for p in PARALLEL_PATTERNS)
    stats.explain_hits = sum(len(re.findall(p, text)) for p in EXPLAIN_PATTERNS)

    has_hook, hook_hit = _hook_status(text)
    if has_hook:
        stats.hook_words = [hook_hit]
        stats.hook_note = ""
    else:
        stats.hook_words = []
        stats.hook_note = f"总结式收尾：{hook_hit}" if hook_hit else "结尾没有事件或问题"

    sentences = [s for s in re.split(r"[。！？\n]", text) if s.strip()]
    if sentences:
        stats.avg_sentence_len = round(
            sum(count_hanzi(s) for s in sentences) / len(sentences), 1
        )

    findings: list[Finding] = []

    # 1. 字数门槛
    if stats.chars < 1000:
        findings.append(Finding(
            "R01", "字数不够入库", "high",
            f"全文 {stats.chars} 字",
            "起点要求正文分卷首章满 1000 字才进入待审列表。",
            "先补到 1000 字以上；但别用设定和旁白凑字数。",
            group="gate",
        ))
    elif stats.chars < 3000:
        findings.append(Finding(
            "R02", "样本偏短，看不出开篇效率", "mid",
            f"全文 {stats.chars} 字",
            "3000 字以内很难判断代入感和期待感是否立住。",
            "至少给到 3000–6000 字，最好是前三章。",
            group="gate",
        ))

    # 2. 字墙
    if stats.longest_paragraph > 300:
        findings.append(Finding(
            "R03", "字墙：单段过长", "high",
            f"最长一段 {stats.longest_paragraph} 字",
            "手机阅读时代，超过 300 字的段落会劝退读者。",
            "拆段。一段只做一件事，长短交错。",
            group="pace",
        ))
    elif stats.longest_paragraph > 200:
        findings.append(Finding(
            "R04", "段落偏长", "mid",
            f"最长一段 {stats.longest_paragraph} 字",
            "阅读节奏会拖，尤其在开头。",
            "把 200 字以上的段落拆成两到三段。",
            group="pace",
        ))

    # 3. 设定压剧情
    if stats.setting_density >= 0.35:
        findings.append(Finding(
            "R05", "设定压剧情", "high",
            f"开头 30% 的段落中 {stats.setting_density:.0%} 出现设定/系统类词",
            "读者是来看人出事的，不是来上课的。设定占得越多，人越立不住。",
            "只留一个必须现在讲的设定，其余往后挪；把设定改成主角因不懂规则而吃亏的戏。",
            group="setting",
        ))
    elif stats.setting_density >= 0.20:
        findings.append(Finding(
            "R06", "设定偏多", "mid",
            f"开头 30% 的段落中 {stats.setting_density:.0%} 出现设定/系统类词",
            "设定已经开始抢戏，人物动作会被稀释。",
            "删掉解释性设定，保留能被角色演出来的部分。",
            group="setting",
        ))

    # 4. 抽象大词
    if stats.abstract_hits >= 3:
        w, p = _find_first(paragraphs, ABSTRACT_WORDS)
        findings.append(Finding(
            "R07", "写梦里的故事", "mid",
            f"抽象大词出现 {stats.abstract_hits} 次，如「{w}」：{_clip(p)}",
            "开篇讲世界真相、万年前、大道因果，读者没有落脚点。",
            "把镜头拉回地面：一条街、一间屋、一个人、一件具体的损失。",
            group="setting",
        ))

    # 5. 分卷/楔子
    m = re.search(VOLUME_PATTERN, text)
    if m:
        findings.append(Finding(
            "R08", "新人分卷/楔子", "mid",
            f"出现「{m.group(0)}」",
            "分卷会断期待感、掉追读，新人尤其明显。",
            "先写一条直线。要分也等有读者之后再分。",
            group="setting",
        ))

    # 6. 对称句式
    if stats.parallel_hits >= 2:
        m2 = re.search(PARALLEL_PATTERNS[0], text)
        ev = _clip(m2.group(0)) if m2 else f"共 {stats.parallel_hits} 处"
        findings.append(Finding(
            "R09", "对称/排比句式", "mid",
            ev,
            "「不……不……」「没有……没有……」是典型的作文腔，读起来假。",
            "拆成不对称的短句，只留一个否定。",
            group="style",
        ))

    # 7. AI 味
    if stats.ai_hits >= 3:
        w, p = _find_first(paragraphs, AI_WORDS)
        findings.append(Finding(
            "R10", "AI 味偏重", "high",
            f"高频词命中 {stats.ai_hits} 次，如「{w}」：{_clip(p)}",
            "连接词、情绪词密集，句式整齐，是机器稿的典型特征；起点 2026-04-21 公告明确反对 AI 替代真人完成核心内容。",
            "删连接词，句子长短交错；把情绪写成动作和台词。",
            group="style",
        ))
    elif stats.ai_hits >= 1:
        findings.append(Finding(
            "R11", "有 AI 腔", "low",
            f"高频词命中 {stats.ai_hits} 次",
            "还不算严重，但已经开始像模板。",
            "把「缓缓」「微微」「仿佛」逐个删掉试试。",
            group="style",
        ))

    # 8. 章末钩子
    if not has_hook:
        tail = text[-160:]
        anti = _hook_status(text)[1]
        evidence = f"结尾出现「{anti}」：{_clip(tail, 60)}" if anti else f"结尾 160 字：{_clip(tail, 60)}"
        findings.append(Finding(
            "R12", "章末没有钩子", "high",
            evidence,
            "读完这一章，读者不知道下一章要发生什么，就不会点下一章。",
            "结尾给一个新事实、一个威胁或一个选择，用事件断章，别用旁白总结。",
            group="hook",
        ))

    # 9. 解释性旁白
    if stats.explain_hits >= 2:
        ev = _first_explain_match(text) or f"{stats.explain_hits} 处"
        findings.append(Finding(
            "R13", "讲义式旁白", "mid",
            f"出现「{ev}」等解释句 {stats.explain_hits} 次",
            "作者在给读者上课，人物不在场。",
            "删掉解释，让角色在对话和行动里暴露规则。",
            group="setting",
        ))

    # 10. 对话太少
    if paragraphs and stats.dialogue_ratio < 0.15:
        findings.append(Finding(
            "R14", "几乎没有人说话", "low",
            f"含对话的段落占 {stats.dialogue_ratio:.0%}",
            "开篇全是叙述，人物关系立不起来。",
            "加一场有冲突的对话，别加闲聊。",
            group="voice",
        ))

    # 11. 主角无具体身份
    first = text[:300]
    if first.count("他") >= 6 and not re.search(r"我叫|名叫|名字|是(?:个|一个)", first):
        findings.append(Finding(
            "R15", "开头没有具体的人", "mid",
            _clip(first, 60),
            "前 300 字只有「他」，没有名字、身份、处境，读者代入不了。",
            "第一段给名字、地点、一个正在做的动作，再加一个眼前的麻烦。",
            group="character",
        ))

    score = heuristic_score(findings)
    return {
        "title": title,
        "genre": genre,
        "stats": asdict(stats),
        "findings": [f.to_dict() for f in findings],
        "score": score,
        "level": score_level(score),
    }


def heuristic_score(findings: list[Finding]) -> int:
    """同一维度只扣最重的一次，避免设定类问题被扣三遍。"""
    penalty = {"high": 11, "mid": 5, "low": 2}
    worst: dict[str, int] = {}
    for f in findings:
        g = f.group or f.id
        p = penalty[f.severity]
        worst[g] = max(worst.get(g, 0), p)
    score = 78 - sum(worst.values())
    return max(8, min(84, score))


def score_level(score: int) -> str:
    if score < 20:
        return "推翻重写"
    if score < 35:
        return "扑街相"
    if score < 50:
        return "可改"
    if score < 65:
        return "可投"
    if score < 80:
        return "编辑会找你"
    return "爆款相"
