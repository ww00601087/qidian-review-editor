# 编辑X口径审稿 Agent

> 一个开源的网文开篇审稿 Agent：按一套自建的编辑审稿口径（代号「编辑X」）给分数、挑致命问题、留原文证据、出改稿动作。
> 只审稿，不代写，不承诺签约。

[![CI](https://github.com/OWNER/editorx/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/editorx/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

---

## 先说清楚：这不是什么

- **不对应任何真实编辑**，不是阅文/起点编辑，不代表平台。
- **不承诺签约、推荐位、稿费**。任何「按这个改就能签」的说法都是骗人的。
- **不编造引述**。知识库里只有结论层面的口径条目（V1–V27），不存原话、账号、时间、链接，也不声称对应某个真人。
- **不替作者写正文**。默认只给「删哪、挪哪、补什么、换什么」。

「编辑X」是匿名代号。若平台或任何个人对项目名称、内容有异议，会立刻改名或下架。

---

## 它怎么审

五个判断，顺序不能反：

1. 这是不是**人间的故事**，还是设定和名词。
2. 开头有没有**代入感**：我是谁、我在哪、我怕什么、我要什么。
3. 有没有**期待感**：读完想不想点下一章。
4. **题材**有没有受众，笔力配不配。
5. **设定**有没有压过剧情。

文字只减分，不加分。文笔好但故事不行，照样低分。

分数锚点（模拟卡，不是官方标准）：

| 分数 | 判断 |
|---|---|
| 0–19 | 推翻重写 |
| 20–34 | 扑街相 |
| 35–49 | 可改 |
| 50–64 | 可投 |
| 65–79 | 编辑会找你 |
| 80+ | 爆款相 |

---

## 快速开始

### 方式一：当 Agent Skill 用

```bash
git clone https://github.com/OWNER/editorx.git
```

把整个目录放进你的 skills 目录，或在 Claude Code / Codex / Cursor 里直接打开 `SKILL.md`。模型会按 `prompts/system.md` 的口径审稿。

### 方式二：命令行（零依赖）

需要 Python 3.9+，不需要 pip 安装任何东西。

```bash
# 只跑机器体检：字数、字墙、设定密度、AI 腔、章末钩子
python -m editorx rules examples/sample-draft.md --title 大道之始 --genre 玄幻

# 机器体检 + 模型审稿（任意 OpenAI 兼容接口）
export OPENAI_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://api.openai.com/v1   # 可换成 DeepSeek / Kimi / 本地 vLLM
export OPENAI_MODEL=gpt-4o-mini
python -m editorx review examples/sample-draft.md --title 大道之始 --genre 玄幻

# 不想配 Key：导出提示词，自己粘到任意模型
python -m editorx prompt examples/sample-draft.md --lean

# 多章连审：自动按「第X章」切分，查钩子重复、主角有没有输过、对手有没有动手
python -m editorx chapters examples/sample-3chapters.md --title 我在末世开超市 --genre 都市

# 和你自己放的同类开篇对标（本地样本，不抓站）
python -m editorx benchmark examples/sample-draft.md --dir examples/benchmark-samples --genre 都市

# 把审稿写进写作项目：生成 _审稿/ 下的独立审稿单，不改正文
python -m editorx audit 第001章.md --project . --title 我在末世开超市
```

Windows PowerShell：

```powershell
$env:OPENAI_API_KEY="sk-xxx"
python -m editorx review examples\sample-draft.md --title "大道之始"
```

### 方式三：只读知识库

不想跑代码，也可以直接读 `knowledge/`，当一份「编辑X口径 + 起点规则」的速查手册。

---

## 输出长什么样

完整示例见 [`examples/sample-report.md`](examples/sample-report.md)。

```markdown
## 一句话结论
这不是小说开头，是设定说明书。

## 分数
18 / 100（扑街相）

## 三个致命问题
1. 设定压剧情 —— 开头三成篇幅在讲面板和境界表，人还没开始活。
   - 证据：「这个世界分为九重天，每一重天都有不同的境界划分」
   - 为什么致命：读者点进来是看人出事，不是来上培训课。
   - 改法：面板只留一行任务，境界表整段删掉，后面用一场打不过的仗带出来。
```

机器体检部分（不调用模型也能跑）：

```markdown
| 项 | 值 |
|---|---|
| 字数 | 922 字 |
| 设定密度（开头30%） | 67% |
| AI 高频词 | 10 次 |
| 章末钩子 | 总结式收尾：才刚刚开始 |
```

---

## 项目结构

```text
editorx/
├── SKILL.md                  # Agent Skill 入口
├── prompts/
│   └── system.md             # 人格、判断顺序、打分锚点、输出格式
├── knowledge/
│   ├── editor-x-views.md       # 编辑X 审稿口径（匿名）
│   ├── anti-patterns.md      # 十种常见死法
│   ├── genre-notes.md        # 题材适配
│   ├── qidian-rules.md       # 起点官方规则速查
│   ├── ai-writing-signals.md # AI 写作特征速查（强弱信号、网文专项、误报边界）
│   └── glossary.md           # 术语表
├── tools/
│   ├── scorecard.md          # 评分卡
│   ├── opening-audit.md      # 开篇体检表
│   ├── retention-check.md    # 追读检查
│   ├── genre-fit.md          # 题材检查
│   ├── fix-list.md           # 改稿清单
│   └── submission-check.md   # 投稿前清单
├── editorx/
│   ├── cli.py                # 命令行
│   ├── heuristics.py         # 单章机器体检（纯标准库）
│   ├── chapters.py           # 切章 + 三章结构判断
│   ├── benchmark.py          # 本地样本对标
│   ├── reviewfile.py         # 审稿落盘：写作项目里的独立审稿单
│   ├── settings.py           # 先读大纲/人设/框架，再判章节
│   ├── prompt.py             # 提示词组装
│   ├── llm.py                # OpenAI 兼容客户端
│   └── report.py             # 报告渲染
├── examples/
│   ├── sample-draft.md       # 故意写坏的单章示例
│   ├── sample-3chapters.md   # 故意写坏的三章示例
│   ├── sample-report.md      # 对应审稿报告
│   ├── sample-audit.md       # 项目内审稿单示例（audit 生成）
│   └── benchmark-samples/    # 自制演示样本（不是别人的正文）
├── benchmarks/
│   └── README.md             # 样本库说明；你自己的样本放这里，已被 git 忽略
├── tests/                    # 37 个回归测试
└── docs/
    ├── architecture.md
    ├── publish-to-github.md
    └── disclaimer.md
```

---

## 机器体检都查什么

不依赖大模型，先把能数清的数清：

| 检查 | 判定 |
|---|---|
| 字数门槛 | <1000 字不够入库 |
| 字墙 | 单段 >300 字 |
| 设定密度 | 开头 30% 段落中设定词占比 ≥35% |
| 抽象大词 | 大道、因果、诸天、万年前等 ≥3 次 |
| 分卷/楔子 | 出现「第一卷」「楔子」 |
| 对称句式 | 「不…不…」「没有…没有…」≥2 处 |
| AI 腔 | 然而、缓缓、微微、嘴角勾起等 ≥3 次 |
| 章末钩子 | 结尾 160 字无事件/问题，或出现「才刚刚开始」式总结 |
| 讲义旁白 | 「所谓」「这个世界分为」「按照设定」≥2 处 |
| 对话占比 | <15% |
| 开头无人 | 前 300 字「他」≥6 次且无名字/身份 |
| 破折号密度 | 每千字 ≥6 次提示，≥12 次报警（<300 字不判） |
| 提示语/空转句 | 「核心是：」「说白了：」「主要有以下几种：」≥3 处 |
| 句长过于均匀 | 句长变异系数 <0.35（≥15 句才判） |
| 段落过于整齐 | 段落长度变异系数 <0.28（≥6 段才判） |
| 对话缺语气词 | 对话段落 ≥3，每百字语气词 <1.2 个 |
| 伪精确量词 | 一丝、半寸、半分、三分等每千字 ≥4 提示，≥8 报警 |
| 「的」字堆砌 | 每百字 ≥9 个 |
| 语气标签 | 「语气平平/淡淡地说/面无表情」每千字 ≥3 提示，≥6 报警 |
| 主角太稳 | 对话 ≥8 段、冷静类词 ≥3、生理反应 ≤1；人设声明冷静则豁免 |

同一维度只扣一次分，避免「设定类问题被扣三遍」。机器分只作参考，最终判断在模型审稿。

关于「AI 味」：这些规则依据的是公开检测研究和中文语料实测，详见 [`knowledge/ai-writing-signals.md`](knowledge/ai-writing-signals.md)。**强信号成簇出现才提，单个破折号、单个比喻、正式文风属于弱信号**——中文实测里人类用比喻是 AI 的 2.4 倍，用设问是 17 倍，别把「工整流畅」直接当成机器稿。

---

## AI 特征检测（v0.3）

机器体检新增四项数得出来的特征：破折号密度、提示语与空转句、句长变异系数、段落长度变异系数。依据是检测工具公开口径、ACL 论文和 283 万字中文语料实测，全部整理在 [`knowledge/ai-writing-signals.md`](knowledge/ai-writing-signals.md)。

三条纪律：

1. 只描述文本特征，**不判定作者是否用了 AI**，不拿检测分数当结论。
2. 强信号要成簇出现才提；单个破折号、单个比喻、正式文风是弱信号，不提。
3. 平台口径只引公告原词，不编造量化分数线。

误报不是理论问题：朱雀官方承认网文、小学生作文容易误判；Pangram 曾把一位否认用 AI 的作家判为 78% AI，出版商据此撤稿。

**v0.5 补的三项，来自番茄读者对“噎人”的具体吐槽**：

| 检查 | 判定 | 说明 |
|---|---|---|
| 对话缺语气词 | 对话段 ≥3，每百字 <1.2 个 | 该有“啊/呢/吧/嘛”的地方没有，读起来像念稿 |
| 伪精确量词 | 每千字 ≥4 提示、≥8 报警 | 一丝、半寸、半分、三分，量了等于没量 |
| 「的」字堆砌 | 每百字 ≥9 个 | 修饰词多、定语套定语 |

**v0.6 补的两项，针对「主角像木头」**：

- **语气标签**：说话前先贴「语气平平」，等于替读者判了情绪死刑。判据不是词，是标签有没有替动作、气息干活。
- **绝对冷静**：全章不慌不抖、只有皱眉和青筋，人物贴不上。除非人设写明了冷静型——项目会先读 `_设定/`、大纲、人设，读到「冷静/寡言/面不改色」就自动豁免，不硬扣。

设定文件的读法：`audit --project <项目根>` 会自动扫 `_设定/`、`设定/`、`设定集/`、`bible/`，以及根目录文件名含「大纲/粗纲/细纲/框架/人设/设定/世界观」的 md、txt。也可以用 `--settings 路径` 手动指定，可重复。

伪精确的判据不是词，是**有没有后果**：缩半寸要接着写刀擦过哪里；没后果就是装饰。语气词也不是越多越好——全员一个口癖比没有更假。

---

## 审稿落到写作项目（v0.4）

前面几个命令都是「打印报告」，看完就没了。`audit` 不一样：它把审稿写成你写作项目里的独立文件，和正文放在一起，能勾、能对比、能被别的脚本读。

```bash
python -m editorx audit 第001章.md --project . --title 我在末世开超市 --genre 都市
python -m editorx audit 前三章.md --project . --llm   # 单章时才调用模型写编辑意见
```

生成结构：

```text
我的小说/
├── 第001章.md            # 正文，一个字不动
└── _审稿/
    ├── 第001章_审稿.md   # 审稿单
    ├── 00_汇总.md        # 多章时才有
    └── _history/         # 每次重审，旧版自动归档
```

审稿单固定六段：

| 段 | 内容 |
|---|---|
| 一、结论 | 分数、问题数量、能不能投 |
| 二、机器统计 | 字数、设定密度、AI 特征等 |
| 三、问题清单 | 表格：ID、级别、证据、改法、勾选框 |
| 四、编辑意见 | 调了模型才有 |
| 五、改稿回执 | 作者填「已改 / 不修 / 未改」 |
| 六、与上一版对比 | 分数变化、已消失、仍存在、新增 |

**它能接进流水线**：文件头有 front matter，脚本可以直接读。

```yaml
---
chapter: 单章
draft: ../第001章.md
score: 27
level: 扑街相
findings: R01,R05,R07,R09,R10,R12
model: machine-only
---
```

`findings` 是本次命中的问题 ID，`score` 是机器分。你的写作脚本可以据此决定「这章没过，先别发」。

**重审会做三件有用的事**：

1. 旧版进 `_history/`，不丢证据。
2. 对比问题 ID：哪些消失、哪些还在、哪些新增。
3. 回读你的回执：标了「已改」但复检仍在的，单独点名——通常意味着没改到点上。

**它不改正文**，也不覆盖你手写的批注（批注请写在回执栏，重审会保留状态）。多章时每章一份审稿单，另有 `00_汇总.md` 放三章结构问题。

---

## 多章连审（v0.2）

单章看不出的问题，三章连在一起就露了。`chapters` 会自动按「第X章 / 第 1 章 / Chapter N」切分，逐章跑体检，再判断章与章之间：

| 全局检查 | 判定 |
|---|---|
| 钩子重复 | 前三章有两种以上同一结尾类型（总结/危机/揭秘/选择/反常/承诺） |
| 主角没输过 | 前三章检不出失败、受伤、被压制 |
| 连续两章没对手 | 两章都没有对手的动作 |
| 每章都在讲设定 | 三章设定密度都 ≥20% |
| 第一章没有人 | 前 300 字没有姓名或具体身份 |
| 章长忽长忽短 | 最长章是短章的 2 倍以上 |

`review` 也支持多章：直接把三章扔进去，提示词会自动带上结构摘要，模型除了开篇还要判三章有没有递进（会多耗一点 token）。

> 这几条是**近似判断**，靠词表和位置，不理解语义。它说「没输过」不等于真没输，只等于没检出明确信号。

---

## 样本对标（v0.2）

不做榜单抓取。原因有三个：站点有反爬、榜单每天变、把别人的正文塞进公开仓库有版权问题。

改成你自己放样本：把 2–10 篇**同类、近期、成绩过得去**的开篇放进 `benchmarks/<分类>/`，跑：

```bash
python -m editorx benchmark 我的稿.md --dir benchmarks/都市 --genre 都市
```

它输出逐篇对照表 + 中位数 + 差异项，只回答「你和同类哪里不一样」，不回答「你错」：

| 差异 | 判定 |
|---|---|
| 设定密度高于样本 1.5 倍 | 高 |
| 第一个冲突出现得比样本晚 8% 篇幅 | 中 |
| 对话占比不到样本一半 | 低 |
| 开头没有具体的人 | 高 |

样本只在本机读，不上传、不联网。`.gitignore` 已排除 `benchmarks/*/`，只留说明文件。

---

## 维护知识库

1. **只收结论**。每条口径写成可执行的判断句，不写原话、不附链接、不记账号、时间、职位。
2. **有争议的单列**。V22（多女主那条）标「有争议」，只作现象描述，不当写作要求。
3. **规则标日期**。起点规则会改版，`qidian-rules.md` 顶部写清整理时间和「以后台为准」。
4. **不收传闻与私人信息**。涉及具体编辑的身份、职务、收入、纠纷，一律不进知识库。

---

## 路线图

- [x] v0.1 机器体检 + 模型审稿 + Skill 入口
- [x] v0.2 多章连审（前三章结构判断）+ 本地样本对标
- [x] v0.3 AI 写作特征检测（四项可数指标 + 知识库）
- [x] v0.4 审稿单落盘：写作项目内独立文件、回执、历次对比
- [ ] v0.5 长线一致性（人物、伏笔、时间线跨章检查）
- [ ] v0.6 Web 单页版（本地打开，Key 只存浏览器）

---

## 参考与致谢

做这个项目之前，参考了 GitHub 上几个同类项目的结构，但没有抄内容：

- [TianHengZhuang/Chinese-WebNovel-Master](https://github.com/TianHengZhuang/Chinese-WebNovel-Master)：多 Agent 工作流 + 平台知识库 + Editor 审稿角色，本项目沿用了「prompts / knowledge / tools / examples」的组织方式。
- [ranshangyanyin/writing-editor](https://github.com/ranshangyanyin/writing-editor)：单文件、本机、隐私友好的审稿助手，本项目沿用了「只审不写」「不带外部依赖」的克制。
- [Calliope-Editor/writing-skills](https://github.com/Calliope-Editor/writing-skills)：critique-only 的 Agent Skills 思路。

口径条目为匿名整理，不指向具体个人、账号或机构，详见 [`knowledge/editor-x-views.md`](knowledge/editor-x-views.md)。

---

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。欢迎补充口径条目、修正规则时效、增加测试用例。

## License

MIT。见 [`LICENSE`](LICENSE)。

## 免责声明

本项目与任何真实编辑、阅文集团、起点中文网无任何隶属或合作关系。名称中的「编辑X」仅表示审稿口径的来源，不表示授权、代言或官方身份。所有分数均为模拟，不构成投稿建议或收益承诺。
