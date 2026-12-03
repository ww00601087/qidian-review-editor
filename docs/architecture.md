# 架构

## 数据流

```text
稿件 (txt/md)
   │
   ├─→ heuristics.analyze() ──→ 机器体检 JSON ──┐
   │                                            │
   └─→ prompt.build_user() ←───────────────────┘
                │
                ├─→ prompt.build_system() ← prompts/system.md
                │                          ← knowledge/*.md
                ↓
        llm.chat()（OpenAI 兼容）
                ↓
        report.render_review()
                ↓
           Markdown 报告
```

`rules` 子命令只走左分支，不联网。`prompt` 子命令只组装、不调用。`review` 才需要 API Key。

## 为什么零依赖

- 装的人越多，依赖越容易坏。只用标准库，`git clone` 就能跑。
- 审稿是低频、长文本任务，不需要异步和重试框架。
- 想接自己的模型，改 `OPENAI_BASE_URL` 就行；本地 vLLM、DeepSeek、Kimi 都兼容 OpenAI 协议。

## 提示词分层

| 层 | 文件 | 作用 |
|---|---|---|
| 人格层 | `prompts/system.md` | 判断顺序、打分锚点、语言风格、硬边界 |
| 事实层 | `knowledge/xinghe-views.md` | 星河说过什么，来源类型是什么 |
| 方法层 | `knowledge/anti-patterns.md`、`tools/*` | 怎么查、怎么给改法 |
| 规则层 | `knowledge/qidian-rules.md` | 平台硬门槛，带时效声明 |
| 上下文层 | `prompt.build_user()` | 稿件 + 机器体检结果 |

分层的好处：换人格只改 system.md；换平台只改 qidian-rules.md；换模型不用改任何一层。

## 机器体检的定位

它不判断「好不好看」，只判断「形式对不对」。作用是：

1. 给模型一个可核对的底稿，减少它漏看明显问题。
2. 让没有 API Key 的人也能得到一些反馈。
3. 给测试提供稳定的断言点。

机器分和模型分可以差很多。差得离谱时，优先信模型对故事的判断，但要让它说清理由。

## 扩展点

- 多章审：把 `draft` 改成章节列表，`build_user` 里按章切分。
- 竞品对照：新增 `knowledge/benchmarks.md`，存同分类开篇结构。
- Web 版：`xinghe/` 原样复用，套一个本地 Flask/FastAPI 或纯前端。

## 不做的事

- 不做自动续写。审稿和写作分开，避免「又当运动员又当裁判」。
- 不做榜单抓取。数据源不稳定，且容易变成「教你抄榜」。
- 不做签约预测模型。没有官方数据，预测就是编。
