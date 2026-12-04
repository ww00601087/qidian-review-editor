# 编辑X口径审稿 Agent

一个开源的网文开篇审稿 Agent：按一套自建的编辑审稿口径，给分数、挑致命问题、留原文证据、出改稿动作，并把审稿单直接写进作者的写作项目。

零依赖，纯 Python 标准库。不配 API Key 也能跑机器体检；配上模型可以补编辑意见。只审稿，不代写。

> 「编辑X」是本项目的匿名代号，指一套自建的编辑审稿口径，不对应任何真实编辑、账号或平台职位。本项目与阅文、起点无隶属或合作关系。

---

## 🧩 不想装 Python？用零安装版

零安装版是**独立仓库**：https://github.com/ww00601087/qidian-review-skill

那里是同一套口径的**纯文本技能包**——没有 Python、没有 Node、没有任何依赖，丢进 AI 工具就能用。

- 放技能目录：复制 `skills/qidian-review-editor/` 到工具的 skills 目录
- 或者干脆：把 `skills/qidian-review-editor/SKILL.md` 全文粘进系统提示词

100 项评分卡逐项判、诊断报告落盘，功能对齐本项目；区别是机器统计为估算（会标「约」），精确计算仍走本项目。两个仓库共用同一份 100 项清单和档位口径，改口径时两边要同步。

---

## ✨ 功能特色

### 核心能力

- **机器体检**：字数、段长、对话比例、标点、AI 高频词、破折号、伪精确量词、语气标签、主角太稳、句长波动、章末钩子
- **100 项评分卡**：逐项 0–100 打分，汇总总分并给档位（重写／直发／内投）
- **先读设定，再判章节**：自动读 `_设定/`、大纲、人设、框架，人设写明「冷静」就不按「不像活人」扣分
- **审稿落盘**：写进 `<项目>/_审稿/`，单章一单、多章逐章加汇总，旧版归档、回执回读、版本对比
- **多章结构检查**：钩子重复、主角没输过、连续两章无对手、每章讲设定、章长突变
- **本地样本对标**：拿自己的稿子和本地同类开篇比，不抓站、不联网

### 输出内容

审稿单（Markdown，带 front matter，方便脚本读）：

- 结论：分数、命中问题数、能不能投
- 先读的设定：这次读了哪些大纲／人设文件
- 机器统计：20 项可数指标
- 评分卡：99 项逐项得分与依据，总分与档位
- 问题清单：ID、级别、证据、改法、勾选状态
- 编辑意见（`--llm`）：按口径写的完整审稿
- 改稿回执与版本对比：标了「已改」但复检仍在的，单独点名

---

## 📁 项目结构

```
editorx/
├── README.md
├── SKILL.md                  # Agent Skill 入口
├── editorx/
│   ├── cli.py                # 命令行：rules/chapters/score/review/prompt/audit
│   ├── heuristics.py         # 机器体检规则 R01–R26
│   ├── scorecard.py          # 100 项评分卡
│   ├── chapters.py           # 多章切分与结构检查
│   ├── benchmark.py          # 本地样本对标
│   ├── reviewfile.py         # 审稿落盘
│   ├── settings.py           # 读大纲／人设／框架
│   ├── report.py             # 报告渲染
│   ├── prompt.py             # 提示词拼装
│   └── llm.py                # 模型调用（可选）
├── knowledge/                # 口径、反模式、平台规则、AI 特征、题材、术语
├── prompts/system.md         # 审稿人系统提示词
├── tools/                    # 评分卡、题材适配表
├── examples/                 # 示例稿与示例审稿单
├── docs/                     # 架构、评分卡说明、免责、发布指引
└── tests/                    # 42 个回归测试
```

---

## 🚀 安装

要求 Python 3.9+，无第三方依赖。

```bash
git clone https://github.com/ww00601087/qidian-review-editor.git
cd qidian-review-editor
python -m editorx --version
```

想装成命令：

```bash
pip install -e .
editorx --version
```

---

## ☁️ 在线运行 / 一键部署

项目零依赖，任何装了 Python 3.9+ 的环境都能直接跑。三种打开方式：

| 方式 | 链接 | 说明 |
| --- | --- | --- |
| GitHub Codespaces | [一键起云端环境](https://codespaces.new/ww00601087/qidian-review-editor) | 按 `.devcontainer` 自动装好 Python 与包，开箱可用 |
| github.dev | [浏览器里打开](https://github.dev/ww00601087/qidian-review-editor) | 不占机器资源，改完直接提交 |
| 本地 AI IDE（Trae / Cursor / VS Code） | 克隆上面那条 `git clone` 地址 | 项目根目录有 `AGENTS.md`，AI 会自动按项目规则跑 |

云端环境起来后，直接在终端执行：

```bash
python -m editorx rules examples/sample-draft.md
python -m unittest discover -s tests -v
```

---

## 用法

```bash
# 单章机器体检
python -m editorx rules 第001章.md --title 我在末世开超市 --genre 都市

# 100 项评分卡
python -m editorx score 第001章.md

# 前三章结构检查
python -m editorx chapters 前三章.md --title 我在末世开超市 --genre 都市

# 机器体检 + 模型审稿（需要 OPENAI_API_KEY）
python -m editorx review 第001章.md --title 我在末世开超市

# 只要可粘贴的提示词
python -m editorx prompt 第001章.md --lean

# 把审稿写成项目里的独立文件（推荐）
python -m editorx audit 第001章.md --project . --title 我在末世开超市
python -m editorx audit 前三章.md --project . --llm    # 单章时追加模型意见
```

审稿单写到：

```
<项目>/
└── _审稿/
    ├── 第001章_审稿.md
    ├── 00_汇总.md
    └── _history/            # 历次版本
```

设定文件自动发现（`audit`）：

```
<项目>/_设定/、设定/、设定集/、bible/
<项目>/大纲.md、粗纲.md、细纲.md、框架.md、人设.md
```

也可以用 `--settings 路径` 手动指定，可重复。

---

## 评分档位

| 总分 | 提示 |
|---|---|
| <60 | 重写吧 |
| 60–69 | 勉强能看，编辑不会过直发，也不会捞 |
| 70–79 | 差不多能看，还是直发 |
| 80–89 | 能看，编辑也会看前 500 字 |
| 90–99 | 建议内投，大概率给修改意见 |
| 100 | 直接内投，等编辑 QQ 号 |

机器只能判约 60 项形式指标，未判项按 55 保守计入；90 以上需要模型或人工把内容项补完。细则见 [`docs/scorecard.md`](docs/scorecard.md)。

---

## 边界

- 不代写正文，只给「删哪、挪哪、补什么、换什么」。
- 不承诺签约、推荐位、稿费。分数是模拟，不是平台标准。
- 不判定作者是否用了 AI，只描述文本特征；强信号成簇出现才提。
- 合规项只做关键词粗筛，最终以平台审核为准。
- 每份审稿单末尾固定一句：仅供参考，如果和你的意向违背，就当我抽风了。

---

## License

MIT
