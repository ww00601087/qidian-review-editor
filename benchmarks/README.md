# 样本库（本地对标用）

把 2–10 篇**同类**开篇放进这里，`benchmark` 命令会拿它们跟你自己的稿子比。

```
benchmarks/
  都市/
    样本A.md
    样本B.txt
  玄幻/
    ...
```

规矩：

- 只放 `md` 或 `txt`，文件名就是样本名。
- 只在本机读，不上传、不联网、不抓站。
- 别人的正文不要提交到公开仓库。`.gitignore` 已经把 `benchmarks/*/` 下的文件排除掉了，只保留这份说明。
- 样本要挑**同类、近期、成绩过得去**的开篇。拿三篇扑街稿当基准，只会让你自我感觉良好。

命令：

```
python -m editorx benchmark 我的稿.md --dir benchmarks/都市 --genre 都市
```

仓库里带了一份自制的演示样本：`examples/benchmark-samples/及格开篇.md`，可以直接跑通看效果。
