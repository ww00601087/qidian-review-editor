# 发布到 GitHub

本项目已在本地初始化好文件，你只需要换成自己的仓库地址。

## 1. 改占位符

把 `README.md` 里的 `OWNER` 换成你的 GitHub 用户名：

```bash
# macOS / Linux
sed -i 's/OWNER/你的用户名/g' README.md

# Windows PowerShell
(Get-Content README.md -Raw) -replace 'OWNER','你的用户名' | Set-Content README.md -Encoding utf8
```

同时改 `.github/workflows/ci.yml` 和 `pyproject.toml` 里的作者信息。

## 2. 本地初始化

```bash
cd xinghe-editor
git init
git add .
git commit -m "feat: 星河口径审稿 Agent v0.1.0"
git branch -M main
```

## 3. 建远程仓库

在 GitHub 上新建一个空仓库，**不要**勾选 README / .gitignore / License，否则会冲突。

```bash
git remote add origin https://github.com/你的用户名/xinghe-editor.git
git push -u origin main
```

## 4. 仓库设置

- **About**：`网文开篇审稿 Agent｜按起点编辑星河的公开口径打分、挑问题、给改法。非官方，不代写。`
- **Topics**：`webnovel` `qidian` `agent` `skill` `llm` `writing` `chinese` `review`
- **License**：选 MIT（与 `LICENSE` 一致）
- 打开 **Issues**，关掉 **Wiki**（知识都在仓库里）

## 5. 发 Release

```bash
git tag -a v0.1.0 -m "v0.1.0: 机器体检 + 模型审稿 + Skill"
git push origin v0.1.0
```

在 GitHub Releases 页面基于 tag 建一个 release，附上 `examples/sample-report.md` 的内容。

## 6. 可选：让别人一键用

在 README 顶部加一条：

```bash
npx skills add 你的用户名/xinghe-editor
```

（如果你的目标环境支持 skills 安装器；不支持就保留 `git clone`。）

## 7. 发布前自查

- [ ] `python -m unittest discover -s tests` 全绿
- [ ] `python -m xinghe rules examples/sample-draft.md` 能出报告
- [ ] README 里的链接没有 404
- [ ] `knowledge/xinghe-views.md` 每条都有来源类型
- [ ] 免责声明在 README 前 20 行内
- [ ] 没有把 `.env`、API Key、私人稿子提交上去

## 8. 以后维护

- 规则改版：只改 `knowledge/qidian-rules.md`，并在文件头更新时间。
- 新增星河观点：必须带链接 + 日期 + 来源类型，否则不收。
- 版本节奏：知识库更新走 patch，新增能力走 minor。
