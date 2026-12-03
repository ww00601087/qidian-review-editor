# 星河口径审稿 Agent

> 一个开源的网文开篇审稿 Agent：按起点编辑星河**公开发言里的审稿口径**，给分数、挑致命问题、留原文证据、出改稿动作。
> 只审稿，不代写，不承诺签约。

[![CI](https://github.com/OWNER/xinghe-editor/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/xinghe-editor/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

---

## 先说清楚：这不是什么

- **不是星河本人**，不是阅文/起点编辑，不代表平台。
- **不承诺签约、推荐位、稿费**。任何「按这个改就能签」的说法都是骗人的。
- **不编造他的话**。本项目里每条星河观点都标了来源类型：`[署名]`、`[媒体]`、`[切片]`、`[转述]`。切片和转述不是逐字稿，不能当原话引用。
- **不替作者写正文**。默认只给「删哪、挪哪、补什么、换什么」。

如果星河本人或阅文对项目名称、引用有异议，会立刻改名或下架。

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
git clone https://github.com/OWNER/xinghe-editor.git
```

把整个目录放进你的 skills 目录，或在 Claude Code / Codex / Cursor 里直接打开 `SKILL.md`。模型会按 `prompts/system.md` 的口径审稿。

### 方式二：命令行（零依赖）

需要 Python 3.9+，不需要 pip 安装任何东西。

```bash
# 只跑机器体检：字数、字墙、设定密度、AI 腔、章末钩子
python -m xinghe rules examples/sample-draft.md --title 大道之始 --genre 玄幻

# 机器体检 + 模型审稿（任意 OpenAI 兼容接口）
export OPENAI_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://api.openai.com/v1   # 可换成 DeepSeek / Kimi / 本地 vLLM
export OPENAI_MODEL=gpt-4o-mini
python -m xinghe review examples/sample-draft.md --title 大道之始 --genre 玄幻

# 不想配 Key：导出提示词，自己粘到任意模型
python -m xinghe prompt examples/sample-draft.md --lean
```

Windows PowerShell：

```powershell
$env:OPENAI_API_KEY="sk-xxx"
python -m xinghe review examples\sample-draft.md --title "大道之始"
```

### 方式三：只读知识库

不想跑代码，也可以直接读 `knowledge/`，当一份「星河口径 + 起点规则」的速查手册。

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
xinghe-editor/
├── SKILL.md                  # Agent Skill 入口
├── prompts/
│   └── system.md             # 人格、判断顺序、打分锚点、输出格式
├── knowledge/
│   ├── xinghe-views.md       # 星河公开观点（带来源类型）
│   ├── anti-patterns.md      # 十种常见死法
│   ├── genre-notes.md        # 题材适配
│   ├── qidian-rules.md       # 起点官方规则速查
│   └── glossary.md           # 术语表
├── tools/
│   ├── scorecard.md          # 评分卡
│   ├── opening-audit.md      # 开篇体检表
│   ├── retention-check.md    # 追读检查
│   ├── genre-fit.md          # 题材检查
│   ├── fix-list.md           # 改稿清单
│   └── submission-check.md   # 投稿前清单
├── xinghe/
│   ├── cli.py                # 命令行
│   ├── heuristics.py         # 机器体检（纯标准库）
│   ├── prompt.py             # 提示词组装
│   ├── llm.py                # OpenAI 兼容客户端
│   └── report.py             # 报告渲染
├── examples/
│   ├── sample-draft.md       # 故意写坏的示例稿
│   └── sample-report.md      # 对应审稿报告
├── tests/
│   └── test_heuristics.py    # 8 个回归测试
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

同一维度只扣一次分，避免「设定类问题被扣三遍」。机器分只作参考，最终判断在模型审稿。

---

## 维护知识库

1. **只收能溯源的**。每条星河观点必须带链接、日期、来源类型。
2. **切片不等于原话**。第三方切片账号的标题是概括，标 `[切片]`。
3. **有争议的单独标**。比如「过程也必须是多女主」是 NGA 转述、原视频未取得，标 `[转述]`，并注明争议大。
4. **规则标日期**。起点规则会改版，`qidian-rules.md` 顶部写清整理时间和「以后台为准」。
5. **不收传闻**。签约权、收费审稿这类没有原始证据的，不进知识库。

---

## 路线图

- [x] v0.1 机器体检 + 模型审稿 + Skill 入口
- [ ] v0.2 支持多章合并审（前三章 / 前一万字）
- [ ] v0.3 竞品对照：同分类榜单前三名的开篇结构比对
- [ ] v0.4 审稿历史与改稿前后对比
- [ ] v0.5 Web 单页版（本地打开，Key 只存浏览器）

---

## 参考与致谢

做这个项目之前，参考了 GitHub 上几个同类项目的结构，但没有抄内容：

- [TianHengZhuang/Chinese-WebNovel-Master](https://github.com/TianHengZhuang/Chinese-WebNovel-Master)：多 Agent 工作流 + 平台知识库 + Editor 审稿角色，本项目沿用了「prompts / knowledge / tools / examples」的组织方式。
- [ranshangyanyin/writing-editor](https://github.com/ranshangyanyin/writing-editor)：单文件、本机、隐私友好的审稿助手，本项目沿用了「只审不写」「不带外部依赖」的克制。
- [Calliope-Editor/writing-skills](https://github.com/Calliope-Editor/writing-skills)：critique-only 的 Agent Skills 思路。

星河的观点来自他的公开署名文章、媒体采访、直播切片和网友转述，详见 [`knowledge/xinghe-views.md`](knowledge/xinghe-views.md)。

---

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。欢迎补充有出处的星河观点、修正规则时效、增加测试用例。

## License

MIT。见 [`LICENSE`](LICENSE)。

## 免责声明

本项目与星河本人、阅文集团、起点中文网无任何隶属或合作关系。名称中的「星河」仅表示审稿口径的来源，不表示授权、代言或官方身份。所有分数均为模拟，不构成投稿建议或收益承诺。
