# 把两处聊天整理成同一份年报

## 1　先说明两边各读到了什么

只处理用户点名或授权的材料，原文和所有中间文件保存在仓库之外。记录两个来源各自的可见范围、选入年份、截至日、时区和未覆盖的月份。不要因为一边有数据就宣称读到了另一边。

**工具可用时**，分别检索、分页读取两处有权访问的会话。注意创建时间、更新时间和实际消息日期不同。用私人对照表保存定位信息。工具读到的记录也可以按下述样例整理成两个本地文件再核对。不要推断未显示的内容。只有摘要而没有时间和用户原文时，保留为笔记，跳过自动引用核对，根据实际证据写年报。

**用户给了文件时**，在 Skill 目录中运行下方命令。替换为真实范围和用户指定的路径，下面是示例路径。只使用明确授权的目录，不要自动扫描个人主目录。

```sh
python3 scripts/collect.py --year 2025 --through 12 --tz Asia/Shanghai \
  --chatgpt ~/private-recap/export.zip \
  --codex-dir ~/private-recap/chosen-sessions \
  --out ~/private-recap/records.jsonl
```

| 来源 | 接收什么 | 边界 |
| --- | --- | --- |
| ChatGPT | `--chatgpt` 可重复。既可用 UTF-8 JSON 数组，也可用 ZIP 中的 conversations.json、conversations-001.json 或 conversations_001.json 等分片。 | 只读当前分支中用户的可见文字，时间戳用秒。不会把整个压缩包解压到磁盘。文件名和结构可能随导出版本变化。 |
| Codex | `--codex` 指定单个 JSONL，可重复。`--codex-dir` 递归选取指定目录下的 rollout-*.jsonl。 | 只取 event_msg / user_message。忽略并行的响应流、工具日志和助手输出。 |
| 两边 | 对齐至选定时区；按绝对时间排序。 | 同来源、同一时刻、去掉首尾空白后相同的文本作为疑似副本只留一条。跨来源相同文字先保留。日期不同或时区信息缺失时不要强行合并。 |

输出每行含 source、slot、thread、row、date、utc、text 和 ref。ref 是本地匹配用的短编号，不能用于公开匿名化。时区决定本地归档月份。月中截止时剔除截止日以后的记录。不支持的格式、缺少权限、没有时间戳、跳过分支、工具分页上限、删除和隐藏内容均可能造成缺口。任何来源零匹配时先核查输入，不要以零填补未知量。

## 2　让 Skill 做语义判断

按月分批阅读 `records.jsonl`。把目标、对象、产物、阶段和日期列成私人底稿。先为每个来源内部的线索去重，再比较两边。

- 同一问题的补充、转述、修正和核查可以指向同一事件。两个产品不代表两件成果。
- 同一个项目几个月后的不同进展可保留为不同事件，再用线索串联。代码请求不等于代码已经运行，运行成功不等于对外发布。用用户确认、可核验的产物或明确结果判断。
- 同一天两次提到「数据」「图」并不能证明是同一个项目。无法确认时先分开。一个消息涉及多件事时，选主要事件引用一次，其他关联用正文转述并独立核实。
- 按 [整理稿契约](workflow.md#整理稿契约) 写 `story.json`。默认不引用原话，只有用户允许且原文核实后才写 prompts。正文要能独立阅读。不要把原始消息、私人链接、文件名和编号塞进正文。
- 写 `links.json`。events 是事件编号到候选记录 ref 数组的映射，每件事至少一条，记录不能跨事件复用。可舍弃无关记录。threads 是最多六条由两处材料共同支持的线索。每条含 title、summary、refs，refs 按时间顺序引用一至六件事。若同一件事在两处都出现，只需引用这件事一次。没有跨平台依据时用空数组。
- 对照表可以核对格式、来源、时间范围和原话。是否真属同一件事由整理者判断。已知事实与推断要分开。删掉某条材料后需重算相关事件和判断。

```sh
python3 scripts/render.py --input ~/private-recap/story.json \
  --records ~/private-recap/records.jsonl --links ~/private-recap/links.json \
  --out ~/private-recap/annual.html
```

用新文件名和 .txt 后缀生成文字版。对照记录只用于校验，成品包含选中的正文、题注、经同意的引文和来源名称。仍是私人文件。只有一般笔记的用户可省略 --records 和 --links，此时不声称进行了两边的自动核对。

## 3　复现虚构样本

以下两步真实运行文件导入与核对。使用新建目录，避免混入个人数据。演示产物标为虚构的是 `--demo research` 模式，下面手动传入的整理稿按私人版处理。

```sh
python3 scripts/collect.py --year 2025 --tz UTC \
  --chatgpt assets/example/conversations.json --codex assets/example/rollout-demo.jsonl \
  --out ~/private-recap/test-records.jsonl
python3 scripts/render.py --records ~/private-recap/test-records.jsonl \
  --input assets/research.json --links assets/example/links.json \
  --out ~/private-recap/test-report.txt
```

检查六月 E22 的两个来源和同一份核查、四月到十月的工具箱进展，以及九月停用的晚饭网页。样本选入 59 条虚构消息，归到 48 件事。月度会话量另由 research.json 的 activity 模拟，与这 59 条消息无换算关系。
