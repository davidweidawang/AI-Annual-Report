# AI 年度报告 使用指南

[回到首页](../README.md) · [看文字版](../showcase/research.txt)

[打开四份互动样报](https://davidweidawang.github.io/AI-Annual-Report/)，点封面即可在线体验。想离线阅读，也可以下载仓库，直接打开 `showcase/` 下的 HTML 文件。

## 挑一个开头

| 风格 | 试读 | 演示参数 |
| --- | --- | --- |
| 插画纪事 | [今年好像没干什么？](https://davidweidawang.github.io/AI-Annual-Report/research.html) | `--demo research` |
| 深空频谱 | [那七行数据，找到了。](https://davidweidawang.github.io/AI-Annual-Report/code.html) | `--demo code` |
| 日落纸刊 | [这一次，我举手了。](https://davidweidawang.github.io/AI-Annual-Report/growth.html) | `--demo growth` |
| 撞色唱片 | [把城市，听了一遍。](https://davidweidawang.github.io/AI-Annual-Report/music.html) | `--demo music` |

前三份从同一位虚构研究生的经历里挑了不同的开头，最后一份是城市录音爱好者的声音日记。点样报左上角的「全部样报」可以切换故事。个人版可以直接告诉 Codex 想用哪个风格，插画纪事需要另备经审阅的配图。

## 先翻哪一页？

点「看故事的下文」，看看这位研究生的晚饭网页。五月，室友想知道今晚煮几杯米。六月，三个人围着一锅饭，用三部手机测一个按钮。到了九月，他们把网页关了。

![两边的记录如何拼出一个小项目的来龙去脉](../showcase/research-threads.webp)

切到「树荫与步行选择」。你会看到，同一次核查在 ChatGPT 和 Codex 各留下一条提问。点哪条都会回到六月的同一件事。

| 哪个月聊得最多？ | 项目之外还有什么？ |
| --- | --- |
| ![模拟会话量对比](../showcase/research-months.webp) | ![周三的游泳课和合租屋的厨房](../showcase/research-life.webp) |

示例使用 42 条虚构 ChatGPT 消息和 17 条虚构 Codex 消息，合计整理出 48 件事、4 个项目。图中的 776 次新会话是另外设定的模拟数据。插图由 AI 生成，人物和经历均为虚构。

## 安装和试跑

需要 Python 3.9+。渲染只用标准库，导入还需要系统时区数据。把 [skills/ai-annual-report](../skills/ai-annual-report) 整个文件夹放入 `~/.agents/skills/`，或放进项目的 `.agents/skills/`。[Codex 官方说明](https://learn.chatgpt.com/docs/build-skills)

macOS 或 Linux 用户可在仓库根目录执行以下命令。若已安装同名 Skill，命令会跳过复制。

```sh
mkdir -p "$HOME/.agents/skills"
if [ ! -e "$HOME/.agents/skills/ai-annual-report" ]; then
  cp -R skills/ai-annual-report "$HOME/.agents/skills/"
fi
```

现在可以把这句话发给 Codex。

> 用 $ai-annual-report 运行 research 示例，生成一份 HTML 和一份 TXT。只用内置虚构记录，不要读取我的聊天。

也可以直接在仓库根目录试跑。

```sh
python3 skills/ai-annual-report/scripts/render.py --demo research --out sample.html
python3 skills/ai-annual-report/scripts/render.py --demo research --out sample.txt
```

## 做自己的年报

1. 准备允许使用的 [ChatGPT 导出](https://help.openai.com/en/articles/7260999-how-do-i-export-my-chatgpt-history-and-data)和 Codex 会话文件，或指定当前环境里可读的授权对话。安装 Skill 本身不会授予账号权限。
2. 告诉 Codex 年份、哪些经历不想提、是否可引用原话，以及私人输出目录。Skill 会检查两边的覆盖月份，再把同一件事放在一起。只有提问的地方不会当成交付。
3. 打开成品，挑一项你记得很清楚的工作，检查日期、进展和归属。再翻到人物画像，点回支撑判断的事件，看看哪些说得准。

文件导入脚本读取受支持格式的用户消息。聊天文字、笔记、整理稿、网页和 TXT 都可能包含隐私，放在仓库之外。用 AI 整理时仍需考虑所用工具的数据处理方式。想公开分享一小段，可以单独做[分享卡](../showcase/card.png)。

[支持的导出格式与合并步骤](../skills/ai-annual-report/references/integration.md) · [编辑与插图](../skills/ai-annual-report/references/workflow.md) · [隐私检查清单](../skills/ai-annual-report/references/privacy.md)

## 只想收一封信

> 用 $ai-annual-report 给我写封年末来信就好。翻翻我年初聊过的事，看看它们后来怎样了。有哪件事你跟我看法不同，也想听你说说。

可以直接在聊天里读。想留一份文件就加一句「另存为 TXT」。完整年报也会以一封信收尾。[读一封虚构样信](https://davidweidawang.github.io/AI-Annual-Report/growth.html#letter)

## 再看一个故事

[声音日记](../showcase/annual.txt)里，有人想录下整座城市。到年底，最舍不得删的声音只有十秒钟，来自一块刚出炉的面包。[在线翻开这份声音日记](https://davidweidawang.github.io/AI-Annual-Report/music.html)，在右上角换主题。

| 深空频谱 | 日落纸刊 | 撞色唱片 |
| --- | --- | --- |
| ![深色光线](../showcase/signal.png) | ![日落纸刊](../showcase/paper.png) | ![撞色唱片](../showcase/pop.png) |

[设计依据](../skills/ai-annual-report/references/design.md) · [十款年报案例](../skills/ai-annual-report/references/patterns.md) · [核心指令](../skills/ai-annual-report/SKILL.md)

如需反馈问题，请使用虚构材料，不要在 Issue 或 PR 里贴个人聊天。运行测试可使用 `python3 -B -m unittest discover -s tests -v`。
