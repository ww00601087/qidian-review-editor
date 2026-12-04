"""百分制多维评分卡。

清单来自用户给定的检查项，按组排列。规则只有两条：

1. 机器只判**数得出来**的项；判不了的标「待判」，不猜。
2. 总分 = 已判项平均，同时报覆盖率——不能 99 项没判，报一个 95 分糊弄人。

档位口径（项目自定，不是平台官方分数）：
    <60   重写吧
    60-69 勉强能看，编辑不会过直发，也不会捞
    70-79 差不多能看，还是直发
    80-89 能看，编辑也会看前 500 字
    90-99 建议内投，大概率给修改意见
    100   直接内投，等编辑 QQ 号
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .heuristics import (
    ANTI_HOOK,
    AI_WORDS,
    ABSTRACT_WORDS,
    analyze,
    count_hanzi,
    split_paragraphs,
)


@dataclass
class Item:
    name: str
    group: str
    rule: str = ""          # 空 = 待模型/人工


def _items() -> list[Item]:
    I = Item
    rows: list[Item] = [
        I("题材火爆程度", "题材"),
        # 基础技术规范
        I("字数达标", "基础技术规范", "words"),
        I("段落长度", "基础技术规范", "para_len"),
        I("对话比例", "基础技术规范", "dialogue_ratio"),
        I("标点滥用", "基础技术规范", "punct_abuse"),
        I("重复用词", "基础技术规范", "repeat_words"),
        I("分章异常", "基础技术规范", "chapter_split"),
        I("标点严重错乱", "基础技术规范", "punct_broken"),
        I("排版格式错乱", "基础技术规范", "layout"),
        I("文体不符", "基础技术规范", "genre_mismatch"),
        # 内容质量
        I("设定逻辑性", "内容质量"),
        I("人物一致性", "内容质量"),
        I("情节逻辑性", "内容质量"),
        I("时间线一致性", "内容质量"),
        I("数值一致性", "内容质量", "number_consistency"),
        # 结构质量
        I("场景覆盖率", "结构质量", "scene_cover"),
        I("信息释放节奏", "结构质量", "info_pace"),
        # 文学质量
        I("句式多样性", "文学质量", "sentence_var"),
        I("感官描写", "文学质量", "senses"),
        I("对话自然度", "文学质量", "dialogue_natural"),
        I("视角一致性", "文学质量", "pov"),
        # 情感体验
        I("情绪曲线", "情感体验", "emotion_curve"),
        I("期待感", "情感体验"),
        I("代入感", "情感体验"),
        I("爽点释放质量", "情感体验"),
        # 平台商业化适配
        I("付费卡点", "平台商业化适配"),
        I("传播潜力", "平台商业化适配"),
        I("平台指标达标", "平台商业化适配", "platform"),
        # 三项单列
        I("AI痕迹密度", "AI 与原创", "ai_density"),
        I("原创辨识度", "AI 与原创"),
        # 编辑审稿
        I("文笔质量", "编辑审稿"),
        I("情节逻辑", "编辑审稿"),
        I("人物一致性", "编辑审稿"),   # 与内容质量同名，报告里合并
        I("情感张力", "编辑审稿"),
        I("叙事节奏", "编辑审稿"),
        I("对话质量", "编辑审稿"),
        I("描写功力", "编辑审稿"),
        # 剧情与推进
        I("章节推进", "剧情与推进", "chapter_advance"),
        I("目标改变", "剧情与推进", "change_goal"),
        I("风险改变", "剧情与推进", "change_risk"),
        I("信息改变", "剧情与推进", "change_info"),
        I("关系改变", "剧情与推进", "change_relation"),
        I("资源改变", "剧情与推进", "change_resource"),
        I("身份改变", "剧情与推进", "change_identity"),
        I("情绪立场改变", "剧情与推进", "change_emotion"),
        I("因果链", "剧情与推进"),
        I("冲突升级曲线", "剧情与推进"),
        I("主角能动性", "剧情与推进"),
        I("核心事件", "剧情与推进"),
        I("信息传递方式", "剧情与推进"),
        I("场景有效性", "剧情与推进"),
        # 钩子与章末
        I("开篇钩子", "钩子与章末", "open_hook"),
        I("章末钩子有效性", "钩子与章末", "end_hook"),
        I("钩子强度分级", "钩子与章末", "hook_strength"),
        I("假钩子识别", "钩子与章末", "fake_hook"),
        I("钩子类型分布", "钩子与章末"),
        I("开篇吸引速度", "钩子与章末", "open_speed"),
        I("黄金三章", "钩子与章末"),
        I("钩子密度", "钩子与章末", "hook_density"),
        I("章末钩子连续性", "钩子与章末", "hook_chain"),
        I("断章张力", "钩子与章末", "cut_tension"),
        # 伏笔与线索
        I("伏笔状态机", "伏笔与线索"),
        I("伏笔推进", "伏笔与线索"),
        I("伏笔回收公平性", "伏笔与线索"),
        I("伏笔窗口管理", "伏笔与线索"),
        I("失联伏笔", "伏笔与线索"),
        I("伏笔回收后余波", "伏笔与线索"),
        I("伏笔与读者问题栈配合", "伏笔与线索"),
        I("读者问题栈推进", "读者问题", "question_stack"),
        I("阶段回答", "读者问题", "stage_answer"),
        # 节奏与爽点
        I("高潮间隔", "节奏与爽点", "climax_gap"),
        I("爽点密度", "节奏与爽点", "payoff_density"),
        I("爽点类型分布", "节奏与爽点"),
        I("升级节奏", "节奏与爽点"),
        I("金手指使用", "节奏与爽点"),
        I("角色存在感", "节奏与爽点", "presence"),
        I("追读比预估", "节奏与爽点"),
        I("情绪债偿还", "节奏与爽点"),
        I("日常/铺垫比例", "节奏与爽点", "daily_ratio"),
        I("信息密度", "节奏与爽点", "info_density"),
        # 开篇与结构
        I("开头不以天气/风景/日常开场", "开篇与结构", "open_weather"),
        I("首句长度", "开篇与结构", "first_sentence"),
        I("黄金三章结构", "开篇与结构"),
        I("章节字数", "开篇与结构", "chapter_words"),
        I("章节字数波动", "开篇与结构", "chapter_var"),
        I("相邻章节字数差异", "开篇与结构", "chapter_adjacent"),
        # 合规与低质
        I("内容导向", "合规与低质"),
        I("涉黄", "合规与低质", "adult"),
        I("暴力", "合规与低质", "violence"),
        I("未成年保护", "合规与低质", "minor"),
        I("特殊职业负面导向", "合规与低质", "profession"),
        I("AI粗制滥造", "合规与低质", "ai_crude"),
        I("结构失常", "合规与低质", "structure_broken"),
        I("提纲式写文", "合规与低质", "outline_style"),
        I("复述剧情", "合规与低质", "recap"),
        I("句式重复堆砌", "合规与低质", "sentence_repeat"),
        I("模板化拼接", "合规与低质", "template"),
        I("空洞水文", "合规与低质", "hollow"),
        I("流水账式叙事", "合规与低质", "ledger"),
        I("无实质情节推进", "合规与低质", "no_progress"),
    ]
    return rows


ALL_ITEMS = _items()


def _clamp(x: float) -> int:
    return max(0, min(100, round(x)))


def _ratio(v: float, lo: float, hi: float) -> int:
    """落在 lo-hi 得 100，越远越低，最低 20。"""
    if lo <= v <= hi:
        return 100
    d = (lo - v) if v < lo else (v - hi)
    span = max(lo, 1e-6) if v < lo else max(1 - hi, 1e-6)
    return _clamp(100 - (d / span) * 70)


def _pct(part: int, total: int) -> float:
    return part / total if total else 0.0


def _context(text: str, chapter_lens: list[int] | None) -> dict:
    paras = split_paragraphs(text)
    first = paras[0] if paras else ""
    sents = [s for s in re.split(r"[。！？\n]", text) if s.strip()]
    first_sent = sents[0] if sents else ""
    head300 = re.sub(r"\s", "", text)[:300]
    tail200 = re.sub(r"\s", "", text)[-200:]
    return {
        "paras": paras, "first": first, "first_sent": first_sent,
        "head300": head300, "tail200": tail200,
        "chapter_lens": chapter_lens or [],
    }


CONFLICT_WORDS = ("血", "死", "杀", "抓", "逃", "刀", "枪", "狱", "审", "账", "火",
                  "毒", "追", "打", "骂", "摔", "跪", "拷", "劫", "抢", "尸", "毒")
SCENE_WORDS = ("屋", "门", "院", "街", "桌", "灯", "雨", "墙", "窗", "车", "店",
               "廊", "房", "田", "河", "桥", "马", "仓", "牢", "狱")
SENSE_WORDS = ("看", "听", "闻", "摸", "冷", "热", "疼", "香", "臭", "光", "声",
               "响", "湿", "干", "硬", "软", "烫", "凉", "腥", "苦", "甜", "酸")
CHANGE_WORDS = {
    "目标": ("要", "必须", "决定", "打算", "非", "得"),
    "风险": ("险", "怕", "死", "完", "麻烦", "追", "查", "暴露", "被抓"),
    "信息": ("知道", "发现", "看出", "听说", "查到", "明白", "原来"),
    "关系": ("信", "背叛", "翻脸", "认", "护", "求", "帮", "卖"),
    "资源": ("钱", "银", "粮", "刀", "印", "权", "位子", "马", "房"),
    "身份": ("升", "贬", "革", "调", "任", "除名", "顶替", "书办", "百户"),
    "情绪": ("怒", "怕", "恨", "急", "笑", "哭", "抖", "咽", "咬牙"),
}


def _rules() -> dict:
    st = {}

    st["genre_heat"] = lambda t, s, c: (60, "题材需外部热度数据，机器只给中性分")

    st["words"] = lambda t, s, c: (_clamp(s["chars"] / 10), f"{s['chars']} 字（1000 字为及格线）")
    st["para_len"] = lambda t, s, c: (
        100 if s["longest_paragraph"] <= 180 else _clamp(100 - (s["longest_paragraph"] - 180) * 0.6),
        f"最长段 {s['longest_paragraph']} 字")
    st["dialogue_ratio"] = lambda t, s, c: (
        _ratio(s["dialogue_ratio"], 0.15, 0.50), f"对话占比 {s['dialogue_ratio']:.0%}")
    st["punct_abuse"] = lambda t, s, c: (
        _clamp(100 - max(0, s["dash_per_k"] - 2) * 8 - max(0, len(re.findall("！", t)) / max(s["chars"], 1) * 1000 - 15) * 2),
        f"破折号 {s['dash_per_k']:.1f}/千字，感叹号 {t.count('！')} 个")
    st["repeat_words"] = lambda t, s, c: (
        _clamp(100 - max(0, _repeat_ratio(t) - 0.04) * 700), f"高频重复占比 {_repeat_ratio(t):.1%}")
    st["chapter_split"] = lambda t, s, c: (
        _chapter_score(c["chapter_lens"], "cv"), _chap_note(c["chapter_lens"]))
    st["punct_broken"] = lambda t, s, c: (
        30 if re.search(r"[，。！？、；：]{3,}", t) else (40 if re.search(r"[\u4e00-\u9fff],|[\u4e00-\u9fff]!", t) else 100),
        "连续标点" if re.search(r"[，。！？、；：]{3,}", t) else "无")
    st["layout"] = lambda t, s, c: (
        40 if re.search(r"^[ \t]+", t, re.M) or re.search(r"\n{3,}", t) else 100, "段首空格/多空行" )
    st["genre_mismatch"] = lambda t, s, c: (
        40 if re.search(r"(?:^|\n)(场景|人物|旁白|镜头)[：:]", t) or t.count("首先") >= 3 else 100,
        "剧本/说明文体" )
    st["number_consistency"] = lambda t, s, c: (
        _clamp(100 - _number_conflict(t) * 20), f"疑似数字冲突 {_number_conflict(t)} 处")
    st["scene_cover"] = lambda t, s, c: (
        _ratio(_scene_ratio(c["paras"]), 0.30, 0.80), f"含场景名词段落 {_scene_ratio(c['paras']):.0%}")
    st["info_pace"] = lambda t, s, c: (
        _clamp(100 - s["setting_density"] * 100), f"开头设定密度 {s['setting_density']:.0%}")
    st["sentence_var"] = lambda t, s, c: (
        _ratio(s["sentence_cv"], 0.40, 0.90), f"句长 CV {s['sentence_cv']:.2f}")
    st["senses"] = lambda t, s, c: (
        _ratio(_per_k(t, SENSE_WORDS), 6, 30), f"感官词 {_per_k(t, SENSE_WORDS):.1f}/千字")
    st["dialogue_natural"] = lambda t, s, c: (
        _clamp(110 - s["tone_label_per_k"] * 12 + min(s["tone_per_100"], 3) * 4),
        f"语气词 {s['tone_per_100']:.1f}/百字，语气标签 {s['tone_label_per_k']:.1f}/千字")
    st["pov"] = lambda t, s, c: (_clamp(100 - _pov_switch(c["paras"]) * 8), f"人称切换 {_pov_switch(c['paras'])} 次")
    st["emotion_curve"] = lambda t, s, c: (
        _ratio(_emotion_span(t), 4, 20), f"情绪词跨度 {_emotion_span(t)} 类")
    st["platform"] = lambda t, s, c: (
        100 if s["chars"] >= 1000 and c["tail200"] and not s["hook_note"] else 70,
        "字数与章末钩子")
    st["ai_density"] = lambda t, s, c: (
        _clamp(100 - s["ai_hits"] / max(s["chars"], 1) * 1000 * 4
               - s["dash_per_k"] * 3 - s["tone_label_per_k"] * 6
               - s["fake_precision_per_k"] * 4 - max(0, s["de_per_100"] - 6) * 6),
        f"AI 词 {s['ai_hits']} 次，破折号 {s['dash_per_k']:.1f}/千字")
    st["chapter_advance"] = lambda t, s, c: (_clamp(40 + _change_kinds(t) * 9), f"变化类型 {_change_kinds(t)}/7")
    st["change_goal"] = lambda t, s, c: (_has_kind(t, "目标"), "目标是否变化")
    st["change_risk"] = lambda t, s, c: (_has_kind(t, "风险"), "风险是否变化")
    st["change_info"] = lambda t, s, c: (_has_kind(t, "信息"), "信息是否变化")
    st["change_relation"] = lambda t, s, c: (_has_kind(t, "关系"), "关系是否变化")
    st["change_resource"] = lambda t, s, c: (_has_kind(t, "资源"), "资源是否变化")
    st["change_identity"] = lambda t, s, c: (_has_kind(t, "身份"), "身份是否变化")
    st["change_emotion"] = lambda t, s, c: (_has_kind(t, "情绪"), "情绪立场是否变化")
    st["open_hook"] = lambda t, s, c: (
        100 if any(w in c["head300"] for w in CONFLICT_WORDS) else 40, "前 300 字有无冲突词")
    st["end_hook"] = lambda t, s, c: (100 if not s["hook_note"] else 40, s["hook_note"] or "有钩子")
    st["hook_strength"] = lambda t, s, c: (
        80 if re.search(r"[？…]|突然|门(被)?开|脚步声", c["tail200"]) else 60, "末段悬置程度")
    st["fake_hook"] = lambda t, s, c: (30 if any(a in c["tail200"] for a in ANTI_HOOK) else 100, "总结式收尾")
    st["open_speed"] = lambda t, s, c: (
        _clamp(100 - _first_conflict(c["head300"]) / 3), f"首个冲突词位置 {_first_conflict(c['head300'])} 字")
    st["hook_density"] = lambda t, s, c: (_ratio(_per_k(t, CONFLICT_WORDS), 3, 20), "冲突词密度")
    st["hook_chain"] = lambda t, s, c: (
        _chapter_score(c["chapter_lens"], "chain"), _chap_note(c["chapter_lens"]))
    st["cut_tension"] = lambda t, s, c: (
        100 if re.search(r"[？…]|“$|门|突然|脚步声|刀|血", c["tail200"]) else 50, "末段是否断在动作上")
    st["question_stack"] = lambda t, s, c: (_clamp(30 + len(re.findall(r"？|为什么|怎么|谁|哪", t)) * 4), "问句密度")
    st["stage_answer"] = lambda t, s, c: (
        100 if re.search(r"(原来|是因为|真相|才知道|竟是)", t) else 50, "本章有无回答")
    st["climax_gap"] = lambda t, s, c: (_ratio(_per_k(t, CONFLICT_WORDS), 3, 20), "冲突密度")
    st["payoff_density"] = lambda t, s, c: (_clamp(50 + s["hook_words"].__len__() * 10), "爽点标记")
    st["presence"] = lambda t, s, c: (
        _clamp(40 + s["dialogue_paragraphs"] * 3), f"对话 {s['dialogue_paragraphs']} 段")
    st["daily_ratio"] = lambda t, s, c: (
        _clamp(100 - s["setting_density"] * 120), f"铺垫/设定占比 {s['setting_density']:.0%}")
    st["info_density"] = lambda t, s, c: (
        _ratio(_per_k(t, tuple(CHANGE_WORDS["信息"])) + _per_k(t, CONFLICT_WORDS), 4, 25), "信息与冲突词密度")
    st["open_weather"] = lambda t, s, c: (
        40 if re.search(r"(天气|阳光|晨光|天色|阴云|下雨|雪|风|日出|早晨|清晨)", c["first"]) else 100,
        "首段是否天气/风景/日常")
    st["first_sentence"] = lambda t, s, c: (
        _clamp(100 - max(0, count_hanzi(c["first_sent"]) - 30) * 2), f"首句 {count_hanzi(c['first_sent'])} 字")
    st["chapter_words"] = lambda t, s, c: (
        _ratio(s["chars"], 2200, 4000), f"{s['chars']} 字")
    st["chapter_var"] = lambda t, s, c: (_chapter_score(c["chapter_lens"], "cv"), _chap_note(c["chapter_lens"]))
    st["chapter_adjacent"] = lambda t, s, c: (_chapter_score(c["chapter_lens"], "adj"), _chap_note(c["chapter_lens"]))
    st["direction"] = lambda t, s, c: (100, "机器不做价值判断，需人工")
    st["adult"] = lambda t, s, c: (0 if re.search(r"(裸|乳房|下体|上床|性交|强奸)", t) else 100, "敏感词命中")
    st["violence"] = lambda t, s, c: (
        100 if _per_k(t, ("血", "死", "尸", "杀", "刀")) < 15 else 60, "暴力描写密度")
    st["minor"] = lambda t, s, c: (60 if re.search(r"(未成年|少女|幼女|十四五岁)", t) else 100, "未成年相关")
    st["profession"] = lambda t, s, c: (70 if re.search(r"(警察|医生|教师|法官).{0,20}(收钱|包庇|勾结)", t) else 100, "职业负面")
    st["ai_crude"] = lambda t, s, c: (
        _clamp(100 - s["ai_hits"] / max(s["chars"], 1) * 1000 * 6), f"AI 词 {s['ai_hits']} 次")
    st["structure_broken"] = lambda t, s, c: (
        40 if s["paragraphs"] and s["longest_paragraph"] > 500 else 100, "超长段")
    st["outline_style"] = lambda t, s, c: (
        30 if s["list_leadin_hits"] >= 3 or re.search(r"^[0-9]+[、.）)]", t, re.M) else 100, "提纲式")
    st["recap"] = lambda t, s, c: (
        _clamp(100 - len(re.findall(r"(他想起|刚才|之前|前面说过|回忆)", t)) * 12), "复述密度")
    st["sentence_repeat"] = lambda t, s, c: (_clamp(100 - _sentence_repeat(t) * 60), "句首重复率")
    st["template"] = lambda t, s, c: (_clamp(100 - _template_ratio(c["paras"]) * 150), "段首连接词比例")
    st["hollow"] = lambda t, s, c: (_clamp(100 - _abstract_ratio(t) * 120), "抽象词密度")
    st["ledger"] = lambda t, s, c: (_clamp(100 - _ledger_ratio(t) * 120), "连续动作句比例")
    st["no_progress"] = lambda t, s, c: (30 if _change_kinds(t) == 0 else 100, f"变化类型 {_change_kinds(t)}/7")
    return st


RULES = _rules()


def _per_k(text: str, words: tuple) -> float:
    chars = count_hanzi(text)
    if not chars:
        return 0.0
    return sum(text.count(w) for w in words) / (chars / 1000)


def _repeat_ratio(text: str) -> float:
    chars = count_hanzi(text)
    if chars < 50:
        return 0.0
    pairs = [text[i:i + 2] for i in range(len(text) - 1)]
    pairs = [p for p in pairs if re.fullmatch(r"[\u4e00-\u9fff]{2}", p) and p not in ("的", "了", "他", "她")]
    if not pairs:
        return 0.0
    top = re.findall(r"[\u4e00-\u9fff]{2}", text)
    from collections import Counter
    c = Counter(top)
    return sum(n for _, n in c.most_common(6)) / chars


def _scene_ratio(paras: list[str]) -> float:
    if not paras:
        return 0.0
    return sum(1 for p in paras if any(w in p for w in SCENE_WORDS)) / len(paras)


def _pov_switch(paras: list[str]) -> int:
    heads = [p[:1] for p in paras]
    return sum(1 for a, b in zip(heads, heads[1:]) if a in ("我", "你") and b in ("他", "她") or a in ("他", "她") and b in ("我", "你"))


def _emotion_span(text: str) -> int:
    kinds = ("怒", "怕", "恨", "急", "笑", "哭", "慌", "冷", "热", "酸", "疼", "闷", "愧", "喜", "悲")
    return sum(1 for k in kinds if k in text)


def _first_conflict(head: str) -> int:
    pos = [head.find(w) for w in CONFLICT_WORDS if w in head]
    return min(pos) if pos else len(head)


def _has_kind(text: str, kind: str) -> int:
    return 100 if any(w in text for w in CHANGE_WORDS[kind]) else 40


def _change_kinds(text: str) -> int:
    return sum(1 for k, ws in CHANGE_WORDS.items() if any(w in text for w in ws))


def _sentence_repeat(text: str) -> float:
    sents = [s.strip() for s in re.split(r"[。！？\n]", text) if s.strip()]
    if len(sents) < 8:
        return 0.0
    heads = [s[:2] for s in sents]
    from collections import Counter
    c = Counter(heads)
    return c.most_common(1)[0][1] / len(sents)


def _template_ratio(paras: list[str]) -> float:
    if not paras:
        return 0.0
    starts = ("然而", "因此", "于是", "随后", "接着", "此时", "与此同时", "另一边", "总之", "总而言之")
    return sum(1 for p in paras if p.startswith(starts)) / len(paras)


def _abstract_ratio(text: str) -> float:
    chars = count_hanzi(text)
    if not chars:
        return 0.0
    return sum(text.count(w) for w in ABSTRACT_WORDS + AI_WORDS) / (chars / 100)


def _ledger_ratio(text: str) -> float:
    sents = [s.strip() for s in re.split(r"[。！？\n]", text) if s.strip()]
    if len(sents) < 8:
        return 0.0
    hit = sum(1 for s in sents if re.match(r"^(他|她|我)(说|走|站|坐|看|拿|推|转|抬|低|点|摇)", s))
    return hit / len(sents)


def _number_conflict(text: str) -> int:
    """粗查：同一句里出现两个不同数量级数字，且都带「石/两/人」。"""
    hits = 0
    for sent in re.split(r"[。！？\n]", text):
        nums = re.findall(r"[一二三四五六七八九十百千万零两0-9]+(?:万|千|百)?(?:石|两|人|年|月|日)", sent)
        if len(nums) >= 2 and len(set(nums)) >= 2 and ("万" in sent or "千" in sent):
            hits += 1
    return hits


def _chap_note(lens: list[int]) -> str:
    return f"{len(lens)} 章，字数 {lens}" if lens else "单章，不判"


def _chapter_score(lens: list[int], mode: str) -> int:
    if len(lens) < 2:
        return 60
    if mode == "adj":
        diffs = [abs(a - b) / max(a, b) for a, b in zip(lens, lens[1:])]
        return _clamp(100 - (sum(diffs) / len(diffs)) * 100)
    avg = sum(lens) / len(lens)
    if not avg:
        return 40
    var = (sum((x - avg) ** 2 for x in lens) / len(lens)) ** 0.5 / avg
    return _clamp(100 - var * 120)


def tier(total: int) -> str:
    if total < 60:
        return "重写吧"
    if total < 70:
        return "勉强能看，编辑不会过直发，也不会捞"
    if total < 80:
        return "差不多能看，还是直发"
    if total < 90:
        return "能看，编辑也会看前 500 字"
    if total < 100:
        return "建议内投，大概率给你修改意见"
    return "直接内投，等编辑 QQ 号"


def score_text(text: str, chapter_lens: list[int] | None = None) -> dict:
    """逐项打分并汇总。返回 {items, total, judged, coverage, tier}。"""
    st = analyze(text)["stats"]
    ctx = _context(text, chapter_lens)

    items: list[dict] = []
    for item in ALL_ITEMS:
        if item.rule and item.rule in RULES:
            score, note = RULES[item.rule](text, st, ctx)
            score = int(score)
            # 检查型项目「没问题」只是及格线，不给满分，避免把坏稿抬起来
            if score == 100 and item.group in ("基础技术规范", "合规与低质"):
                score, note = 85, note + "（无问题＝及格线）"
            items.append({"name": item.name, "group": item.group,
                          "score": score, "note": note, "auto": True})
        else:
            items.append({"name": item.name, "group": item.group,
                          "score": None, "note": "待模型/人工", "auto": False})

    # 同名项合并（清单里「人物一致性」出现两次）
    merged: dict[str, dict] = {}
    for it in items:
        key = it["name"]
        if key in merged:
            merged[key]["note"] += "／清单重复项，已合并"
            continue
        merged[key] = it

    judged = [it for it in merged.values() if it["score"] is not None]
    avg = round(sum(it["score"] for it in judged) / len(judged)) if judged else 0
    # 未判项按 55 分保守计入：不知道就别给高分，档位用这个数
    total = round((sum(it["score"] for it in judged) + (len(merged) - len(judged)) * 55) / len(merged)) if merged else 0
    return {
        "items": list(merged.values()),
        "avg": avg,
        "total": total,
        "judged": len(judged),
        "coverage": len(merged),
        "tier": tier(total),
    }


def render_scorecard(result: dict) -> str:
    rows = ["| 组 | 检查项 | 分 | 依据 |", "|---|---|---|---|"]
    for it in result["items"]:
        s = "—" if it["score"] is None else str(it["score"])
        rows.append(f"| {it['group']} | {it['name']} | {s} | {it['note']} |")
    lines = [
        f"机器已判 **{result['judged']} / {result['coverage']}** 项，已判均分 **{result['avg']}**；"
        f"未判项按 55 分保守计入，总分 **{result['total']}**。",
        "",
        f"档位：**{result['tier']}**（本项目自定口径，不是平台官方分数）",
        "",
        "\n".join(rows),
        "",
        "标「待模型/人工」的项，机器判不了：设定逻辑、人物一致性、伏笔、爽点质量这些要读全文。",
    ]
    return "\n".join(lines)
