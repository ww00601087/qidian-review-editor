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

## 多章与对标（v0.2）

```text
稿件 (md/txt)
   │
   ├─ split_chapters() ──→ 章节列表
   │        │
   │        ├─ analyze() 逐章 ──→ 单章分/钩子/设定密度/对手/输过
   │        └─ 全局判断 ──→ G1–G6 ──→ 多章分
   │
   └─ benchmark.load_samples(dir) ──→ 同类样本
             │
             └─ profile() 逐篇 ──→ 中位数 ──→ B1–B4 差异
```

两点设计取舍：

1. **多章只判结构，不判文字。** 文字好坏需要读，词表判不了；结构（钩子类型、对手出场、主角是否失败）可以近似数出来。所有结论都当提示，不当判决。
2. **对标不抓站。** 起点榜单有反爬、每天变、正文有版权。改成读本地样本目录，用户自己挑 2–10 篇同类开篇。工具只算差异，不给「应该写成样本那样」的结论。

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

- 长线审：把章节列表扩到十卷，加「每卷目标达成率」。
- 改稿对比：存两次 `analyze` 的 JSON，diff 分数与 findings。
- Web 版：`xinghe/` 原样复用，套一个本地 Flask/FastAPI 或纯前端。

## 不做的事

- 不做自动续写。审稿和写作分开，避免「又当运动员又当裁判」。
- 不做榜单抓取。数据源不稳定，且容易变成「教你抄榜」。
- 不做签约预测模型。没有官方数据，预测就是编。
