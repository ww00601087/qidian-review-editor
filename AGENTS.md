# AGENTS.md

给自动化编程工具（Trae / Cursor / Claude Code / Copilot 等）的项目说明。人类读 README.md。

## 这是什么

`editorx` 是一个零依赖的网文开篇审稿 Agent：Python 标准库实现，无第三方依赖。
它按一套自建审稿口径给分数、挑问题、给改法；**只审稿，不代写正文**。

## 环境

- Python 3.9+，无需 `pip install` 任何第三方包
- 可选：设置环境变量接入模型（见 `editorx/llm.py` 与 `.env.example`），不配也能跑机器体检

## 运行方式

一律用模块方式运行，不要直接执行 `editorx/cli.py`：

```bash
python -m editorx --version
python -m editorx rules examples/sample-draft.md          # 机器体检
python -m editorx score examples/sample-draft.md          # 100 项评分卡
python -m editorx chapters examples/sample-3chapters.md   # 多章结构
python -m editorx audit 稿件.md --project ./我的小说       # 审稿落盘到项目内
python -m editorx prompt 稿件.md --lean                   # 导出提示词
```

接入模型后再加 `--llm` 生成编辑意见。

## 改代码时必须守住

1. **零依赖**：不要引入 requests / numpy 等第三方包，只用标准库。
2. **纯函数优先**：`heuristics.py`、`scorecard.py` 的判定逻辑保持可单测、无 IO。
3. **正文不可变**：`reviewfile.py` 只写 `_审稿/`，不得修改作者正文任何字节。
4. **改法不许用伪精确量词**（半拍、半寸、一丝、三分等），审稿意见本身也不许用。
5. **每轮改动必须跑测试**：

```bash
python -m unittest discover -s tests -v
```

现有 42 个测试必须全绿。

## 目录约定

- `prompts/system.md`：审稿人系统提示词，改口径先改这里
- `knowledge/`：口径与反模式知识库
- `tools/`：评分卡与检查表
- `docs/`：架构、评分卡说明、发布指引
- 零安装技能包在**独立仓库** `qidian-review-skill`（https://github.com/ww00601087/qidian-review-skill ），不在本仓库内。改口径时（100 项清单、档位、阈值）必须与该仓库同步，两边不能打架。

## 边界

- 不抓取任何站点数据，样本对标只读本地 `benchmarks/`
- 不判定作者是否用 AI，只描述「像机器稿」的形式特征
- 输出末尾固定追加免责句，不要删除
