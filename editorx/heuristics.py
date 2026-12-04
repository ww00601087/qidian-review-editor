"""机器体检：不依赖大模型，先把能数出来的东西数清楚。

这里的所有检查都是启发式的，只用来定位问题，不替代编辑判断。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict, field
from statistics import mean, pstdev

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
    "综上所述", "由此可见", "这才是", "底层逻辑", "愿我们", "愿你我",
    "归根结底", "说到底",
]

# 提示语冒号 / 空转句：删掉这几个字，意思不变
PROMPT_COLON_PATTERNS = [
    r"(?:核心是|关键是|说白了|本质上|重点在于|问题在于|具体来说|具体而言)[：:]",
    r"(?:主要有以下|包括以下几|可以分为以下几|有以下几种)[^。\n]{0,12}[：:]",
]

# 语气词：只看对话段。AI 的问题是「该有没有、有也不对人」
TONE_WORDS = "啊呢吧嘛呗呀哦啦咯唉嗯嘿"

# 伪精确量词：一丝、半寸、半分、三分……量了等于没量
FAKE_PRECISION_RE = re.compile(
    r"半寸|一寸|几寸|数寸|半尺|半息|半拍|半分|三分|七分|"
    r"一丝|一抹|一缕|一毫|一瞬|须臾|一指"
)

# 语气标签：说话前先贴「语气平平」，等于替读者判了情绪死刑
TONE_LABEL_RE = re.compile(
    r"语气\s*(?:平平|平淡|平静|冰冷|淡漠|淡然|温和|轻柔|不善|低沉|毫无)|"
    r"淡淡(?:地)?(?:说|道|开口|回答|问)|"
    r"面无表情|毫无波澜|不带(?:一丝)?(?:情绪|表情)"
)

# 冷静类词：主角「稳」的痕迹
CALM_RE = re.compile(
    r"冷静|平静|镇定|沉住气|不动声色|面不改色|按捺|压住(?:火|嗓子|情绪|声音)|"
    r"没(?:有)?(?:说话|开口|动|抬头|还嘴|回头)|不慌"
)

# 生理反应：活人被骗不过去的那一下
BODY_REACTION_RE = re.compile(
    r"手(?:一)?(?:抖|颤)|耳鸣|心跳(?:加快|如鼓|乱)|喉头(?:发紧|一紧)|"
    r"后颈(?:发凉|一凉)|发麻|掌心(?:出汗|发湿|全是汗)|胃里(?:一沉|翻)|"
    r"腿(?:发软|一软)|喘不上气|想吐|眼眶(?:发酸|发热)|汗(?:下来|浸|湿)"
)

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
    sentence_cv: float = 0.0
    paragraph_cv: float = 0.0
    dash_per_k: float = 0.0
    prompt_colon_hits: int = 0
    list_leadin_hits: int = 0
    dialogue_paragraphs: int = 0
    tone_per_100: float = 0.0
    fake_precision_hits: int = 0
    fake_precision_per_k: float = 0.0
    de_per_100: float = 0.0
    tone_label_hits: int = 0
    tone_label_per_k: float = 0.0
    calm_hits: int = 0
    body_reaction_hits: int = 0
    setting_files: int = 0
    calm_exempt: bool = False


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


def analyze(text: str, title: str = "", genre: str = "", setting_text: str = "") -> dict:
    """返回 {stats, findings, score, level}。

    setting_text：项目里的大纲/人设/设定文本。只用来判断「冷静是不是设定」，
    不参与打分——设定写得再全，也救不了一章没戏的稿子。
    """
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
        lens = [count_hanzi(s) for s in sentences]
        if lens and mean(lens) > 0:
            stats.avg_sentence_len = round(mean(lens), 1)
            if len(lens) >= 10:
                stats.sentence_cv = round(pstdev(lens) / mean(lens), 2)

    if len(paragraphs) >= 6:
        plens = [count_hanzi(p) for p in paragraphs]
        if plens and mean(plens) > 0:
            stats.paragraph_cv = round(pstdev(plens) / mean(plens), 2)

    dash = len(re.findall(r"—+|――", text))
    if stats.chars:
        stats.dash_per_k = round(dash / (stats.chars / 1000), 2)

    stats.prompt_colon_hits = sum(len(re.findall(p, text)) for p in PROMPT_COLON_PATTERNS)
    stats.list_leadin_hits = len(re.findall(PROMPT_COLON_PATTERNS[1], text))

    dlg_paras = [p for p in paragraphs if any(m in p for m in ('"', "“", "”", "「", "」", "『", "』"))]
    stats.dialogue_paragraphs = len(dlg_paras)
    if dlg_paras:
        dtext = "".join(dlg_paras)
        dchars = count_hanzi(dtext)
        if dchars:
            tone = sum(dtext.count(w) for w in TONE_WORDS)
            stats.tone_per_100 = round(tone / (dchars / 100), 2)

    stats.fake_precision_hits = len(FAKE_PRECISION_RE.findall(text))
    if stats.chars:
        stats.fake_precision_per_k = round(stats.fake_precision_hits / (stats.chars / 1000), 2)
        stats.de_per_100 = round(text.count("的") / (stats.chars / 100), 2)

    stats.tone_label_hits = len(TONE_LABEL_RE.findall(text))
    if stats.chars:
        stats.tone_label_per_k = round(stats.tone_label_hits / (stats.chars / 1000), 2)
    stats.calm_hits = len(CALM_RE.findall(text))
    stats.body_reaction_hits = len(BODY_REACTION_RE.findall(text))

    # 设定里明确写了「冷静/面瘫/寡言」，就不按「不像活人」扣分
    if setting_text and re.search(r"冷静|面瘫|寡言|沉默寡言|克制|不动声色|喜怒不形于色", setting_text):
        stats.calm_exempt = True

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

    # 9. 破折号密度
    if stats.chars >= 300 and stats.dash_per_k >= 12:
        findings.append(Finding(
            "R16", "破折号密度过高", "high",
            f"破折号每千字 {stats.dash_per_k} 次",
            "中文语料实测 AI 约 2.38 次/千字、人类约 0.80 次/千字；但这是弱信号，"
            "不同模型之间能差 40 倍，只说明密度异常，不能据此判定是机器写的。",
            "能换逗号、句号的就换，全篇留 1–3 处真正需要的。",
            group="style",
        ))
    elif stats.chars >= 300 and stats.dash_per_k >= 6:
        findings.append(Finding(
            "R17", "破折号偏多", "mid",
            f"破折号每千字 {stats.dash_per_k} 次",
            "密度已经高于常见人类文本，读起来会有「机器补语」的节奏。",
            "删掉一半，优先删解释性的那种（「——也就是说」「——这意味着」）。",
            group="style",
        ))

    # 10. 提示语冒号 / 空转句
    if stats.prompt_colon_hits >= 3:
        m3 = re.search(PROMPT_COLON_PATTERNS[0], text) or re.search(PROMPT_COLON_PATTERNS[1], text)
        ev = _clip(m3.group(0)) if m3 else f"共 {stats.prompt_colon_hits} 处"
        findings.append(Finding(
            "R18", "提示语与空转句", "mid",
            f"命中 {stats.prompt_colon_hits} 处（列出清单式 {stats.list_leadin_hits} 处），如「{ev}」",
            "删掉这几个字，意思不变，就是在空转。中文实测提示语冒号是人类的 3.8 倍、"
            "只说「有以下几种」却不给内容的空转句是 9.4 倍。",
            "直接说事，别先报节目单。",
            group="style",
        ))

    # 11. 句长过于均匀
    if stats.sentence_cv and stats.sentence_cv < 0.35 and len(sentences) >= 15:
        findings.append(Finding(
            "R19", "句长过于均匀", "mid",
            f"句长变异系数 {stats.sentence_cv}（低于 0.35），平均 {stats.avg_sentence_len} 字",
            "人类长短句交错，机器句长稳定。ACL 2026 实测：AI 文本后段波动比人类低 24%–32%。",
            "插一句 3–5 字的短句，或把一句长的拆成两句；别通篇一个长度。",
            group="pace",
        ))

    # 12. 段落长度过于整齐
    if stats.paragraph_cv and stats.paragraph_cv < 0.28:
        findings.append(Finding(
            "R20", "段落长度过于整齐", "low",
            f"段落长度变异系数 {stats.paragraph_cv}",
            "每段都差不多长，读起来像排版稿；真人会有一段只写一句话。",
            "让某一段只剩一句，让另一段多写两句。",
            group="pace",
        ))

    # 13. 语气词不足（只看对话段）
    if stats.dialogue_paragraphs >= 3 and stats.tone_per_100 < 1.2:
        findings.append(Finding(
            "R21", "对话缺语气词", "mid",
            f"对话 {stats.dialogue_paragraphs} 段，语气词每百字 {stats.tone_per_100} 个",
            "AI 会把人话做「精炼」，对话变得僵硬、没有气口，读者读到该出情绪的地方会被噎住。"
            "但语气词不是越多越好——重点是按人设分配，不是全员一个口癖。",
            "按人物身份补「啊/呢/吧/嘛/呗」，同一角色固定用一两个，别所有人共用。",
            group="voice",
        ))

    # 14. 伪精确量词
    if stats.fake_precision_per_k >= 8:
        m4 = FAKE_PRECISION_RE.search(text)
        ev = _clip(text[max(0, m4.start() - 12): m4.end() + 12]) if m4 else f"共 {stats.fake_precision_hits} 处"
        findings.append(Finding(
            "R22", "伪精确量词堆砌", "high",
            f"每千字 {stats.fake_precision_per_k} 处，如「{ev}」",
            "「一丝提升」「半寸」「缓了半分」——量了等于没量。读者不会拿尺子读，只会觉得假。"
            "关键不在词，在有没有后果：缩半寸要接着写刀擦过哪里，没后果就是装饰。",
            "删掉没有后果的量词；要留就让它改变下一个动作或结果。",
            group="style",
        ))
    elif stats.fake_precision_per_k >= 4:
        findings.append(Finding(
            "R23", "微量词偏多", "mid",
            f"每千字 {stats.fake_precision_per_k} 处",
            "一丝、一抹、半寸这类微量词密度偏高，情绪和变化会被写成同一个刻度。",
            "挑一半换成具体动作或具体数量（「他退了半步，鞋跟踩空」比「退后半步」有用）。",
            group="style",
        ))

    # 15. 修饰词堆砌
    if stats.de_per_100 >= 9:
        findings.append(Finding(
            "R24", "「的」字堆砌", "mid",
            f"每百字 {stats.de_per_100} 个「的」",
            "修饰词多、定语套定语，是机器稿和翻译腔的共同特征；读者读起来累，画面反而糊。",
            "一句话最多留一个「的」，其余改成动词或短句。",
            group="style",
        ))

    # 17. 语气标签代替情绪
    if stats.tone_label_per_k >= 3:
        m5 = TONE_LABEL_RE.search(text)
        ev5 = _clip(text[max(0, m5.start() - 12): m5.end() + 12]) if m5 else f"共 {stats.tone_label_hits} 处"
        findings.append(Finding(
            "R25", "用语气标签代替情绪", "high" if stats.tone_label_per_k >= 6 else "mid",
            f"每千字 {stats.tone_label_per_k} 处，如「{ev5}」",
            "先说「语气平平」，等于替读者把情绪判了死刑。活人说话有气息、有音量、有停顿，"
            "不靠形容词标注。标签越多，人越像木的。",
            "删掉标签，换成听得见、看得见的东西：他把碗放下才开口／声音压在喉咙里／说到一半停了半拍。",
            group="voice",
        ))

    # 18. 主角太稳：默认报，人设声明冷静才豁免
    if (not stats.calm_exempt
            and stats.body_reaction_hits <= 1
            and stats.dialogue_paragraphs >= 8
            and stats.calm_hits >= 3):
        m6 = CALM_RE.search(text)
        ev6 = _clip(text[max(0, m6.start() - 12): m6.end() + 12]) if m6 else f"共 {stats.calm_hits} 处"
        findings.append(Finding(
            "R26", "主角太稳，不像活人（先确认人设）", "low",
            f"冷静类词 {stats.calm_hits} 处（如「{ev6}」），生理反应 0 处，对话 {stats.dialogue_paragraphs} 段",
            "从头到尾不慌不抖，最重的反应只是皱眉、青筋跳。读者贴不上这个人——"
            "活人被吓到，是身体先动、嘴后动。除非人设写明他是冷静型；就算是，也得写成「压出来的冷静」。",
            "给一次真失控：手抖、耳鸣、想吐、说话破音。若人设就是冷静型，把这条写进 `_设定/人设.md`，本项目会自动豁免。",
            group="voice",
        ))

    # 16. 章末钩子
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
