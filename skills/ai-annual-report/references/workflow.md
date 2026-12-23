# 从材料到网页

## 工作区与导入

涉及 ChatGPT 与 Codex 时优先读[合并流程](integration.md)，使用对应表核对来源。示例和真实材料必须分开。

将以下命令放在 Skill 目录运行。示例中的 `~/private-recap` 代表用户选定的仓库外私人目录。Python 3.9+，仅用标准库。演示和渲染不需要登录或 API 密钥。

```sh
python3 scripts/render.py --demo --theme paper --out ~/private-recap/sampler.html
```

对话工具、用户给定的笔记或文件都可作为来源。仅在用户已选定这些导出文件时，按需运行可选的文本筛选脚本。替换年份、截止月份、时区和路径，可重复传入同种参数。

```sh
python3 scripts/collect.py --year 2025 --through 12 --tz Asia/Shanghai \
  --chatgpt ~/private-recap/conversations.json \
  --codex ~/private-recap/chosen.jsonl \
  --out ~/private-recap/candidates.jsonl
```

- ChatGPT 输入为 JSON 数组。每项从 `current_node` 沿 `mapping[].parent` 回溯当前分支，只读可见用户消息的 `content.parts` 字符串及秒级时间戳。缺少当前分支时跳过，不合并历史改写。
- Codex 输入为选定的 JSONL，仅读取带时区时间戳的 `event_msg / user_message` 的 `payload.message`。忽略工具、助手和重复的响应流。其他格式、图片、附件、语音、无时间或无文字的材料需要另行核实。时区依赖系统的 IANA 数据。大文件需能装入内存。
- 输出含私人原文。ref 用于私人核对，utc 用于跨时区排序。`slot` 按 ChatGPT 文件在先、Codex 在后编号，`thread` 是文件内的对话序号，`row` 是遍历序号，并非原始行号。保留编号到来源的私人映射。脚本只筛选到月份，月中截止时再按 `date` 剔除越界项。部分对话或不同版本格式可能缺漏，逐月抽查。有错误时不要把零条匹配解释成年内没有活动。
- 原文仍可能包含粘贴的他人话语、提示词、设备信息或机密。不得将候选文件直接用于发布。候选文本只能证明发过消息。用获授权的成品、原始上下文或用户确认来核对结果。

## 从候选到证据

先在私人工作区做表，按材料生成，不要把这张表放进网页。下例完全虚构。

| 线索 | 核对结果 | 编码 |
|---|---|---|
| 四月三次询问片头剪法，随后明确说发出了第一期 | 同一成品反复沟通，已确认送达 | E05，四月，街角电台，交付 |
| 七月改到第五版，无上线证据 | 五版合为一次尝试 | E08，七月，街角电台，尝试 |
| 十月确认雨季特辑上线 | 与七月同一项目，不同月份、不同阶段 | E11，十月，街角电台，交付 |
| 朋友认为保留杂音更好 | 他人判断，只能转述 | 作为 E11 的细节，不另计 |

计数按一级事件编号去重。活跃月指项目下至少有一条记录的不同月份。交付数指有交付证据的不同事件。同一交付物在两处转发一般只计一次。保留无法归类的讨论，项目之外不必归入项目总数。若仅精选了部分事件，须在范围说明写明统计针对选集。

**写作核对**　把「你太追求完美」改成「七月改到第五版仍没发，四月却能果断删掉片头。也许难处在于没有听众反馈时，怎样判断已经足够好。下次先播三十秒，看看对方能否说出场景。」让事件、反例、假设和实验各自可辨认。

## 科研与生活的多线示例

[今年好像没干什么？](../assets/research.json) 是第二套虚构演示。运行 `python3 scripts/render.py --demo research --out ~/private-recap/research.txt`。改用 .html 后缀生成互动版。未指定故事的 `--demo` 仍使用原来的声音日记。

- 顶层可选 `activity` 是按 1 月至 through 逐月排列的数组，每项只含 month、ChatGPT、Codex 三个整数。会话按首次用户提问所在月份计一次。模拟示例的会话数据为场景设定，不能从精选提问推算。真实记录要有足够的历史数据确定首次提问月份，任一月份或来源未知就省略整个字段。切勿用 0 填补缺口。
- 事件可选 `prompts` 是对象。键只能为 ChatGPT 或 Codex，每个工具最多一条提问，长度上限 300 字符。提问跟随事件，可能来自更早开启的会话。真实年报只用用户授权且核对过的原话。没有引用权限就省略，在正文概括即可。完整网页和 TXT 都会展示这些内容，分享卡不读取它们。

## 整理稿契约

以 [完整虚构样本](../assets/demo.json) 为结构参考。新建空白对象，逐项填写。不要残留样例事实。UTF-8 JSON，拒绝额外字段和重复键。

| 字段 | 规则 |
|---|---|
| year / through | 四位整数年份、最后纳入月份 1–12。自动显示从 1 月到该月的所有月份。 |
| scope | 最多 400 字符。写明截止日、时区、实际来源、筛选和盲区，不写路径。 |
| title / lead | 标题数组 1–2 行，每行最多 18 字符，推荐每行 4–6 个汉字。引子最多 140 字符。 |
| events | 1–5000 项，网页适合精选。每项含唯一 id（E 加 2–5 位数字）、month（整数）、title（≤64）、body（≤600）。项目项同时提供 project（≤60）和 stage（讨论、尝试、交付、复盘）。日常项省略两字段。 |
| life_note | 可选，最多 600 字符。有日常事件时可写一段把不同月份串起来的短文。省略后，纯文字版按月列出日常标题。 |
| questions | 0–8 项，每项含 title、answer、try 和 refs。把其他解释或反例放进 answer。 |
| portrait | 0–8 项，每项含 title、strength、cost、try 和 refs。将反例写入 cost。 |
| refs | 每条判断列 2–12 个不同且存在的事件编号。标题 ≤80 字符，判断的其他文本字段各 ≤500。不同编号仍可能同源，需要作者核查独立性。 |
| letter | 按 SKILL.md「年度来信」写好信，每段一个字符串。年报数组支持 1–10 段，每段最多 600 字符。 |

```sh
python3 scripts/render.py --input ~/private-recap/story.json \
  --theme signal --out ~/private-recap/annual-v1.html
```

若需要纯文本，用 .txt 作为输出后缀，不传主题或卡片参数。文字版和网页使用同一份整理稿，文字版用月份和标题代替可点击的依据。

```sh
python3 scripts/render.py --demo --out ~/private-recap/sampler.txt
python3 scripts/render.py --input ~/private-recap/story.json --out ~/private-recap/annual-v1.txt
```

已有完整整理稿时，运行 `python3 scripts/render.py --input story.json --letter-only --out letter.txt` 可单独保存原信。沿用原有的 `--records` 与 `--links` 核对参数。脚本只提取已写好的正文，不会重新创作。仅在聊天里写信无需准备 JSON。

输出文件必须是新文件。脚本检查结构和引用，语义去重与事实核对由作者完成。默认不写原始会话链接，人物判断可回到页内事件。需要溯源时保留仓库外的私人事件对照表，不要以公开链接代替验证。

## 给网页添加插图

研究生示例自带六幅 AI 插画和[清单](../assets/frames/album.json)。`--demo research` 自动内嵌，纯文字版和分享卡均不包含插图。没有插图清单的年报仍可使用三种动态封面。

为新故事在私人目录单独准备 1–6 张有使用权、已审阅的图片。建议用横向 16∶9 的构图，第一幅的主体靠右，给左侧标题留位置。导出为无元数据、无透明层的普通单帧 WebP，每幅最多 2 MB，文件名仅用英文字母、数字、连字符或下划线。图片与清单放在同一目录，不要用符号链接。

在清单的 frames 数组中为每幅图提供 file、event、caption、alt、place。event 对应事件编号，caption 最多 24 字，alt 最多 180 字。建议题注简短，照顾手机排版。place 可选 cover、life、projects、questions、portrait 或 letter。第一张作为默认封面，全部图片均出现在封面相册，非 cover 的图片也会放进相应章节。图片若呈现想象场景，题注或范围说明应明确标记。收到排除要求时，删除相关图像与文字，重新生成。

逐张检查画面、文件元数据和使用授权，完成后再将清单的 reviewed 设为 true。程序不识别人脸、路牌、屏幕内容等敏感信息。个人版成品含全部插图，不能靠折叠区隐藏隐私。

```sh
python3 scripts/render.py --input ~/private-recap/story.json --album ~/private-recap/art/album.json --out ~/private-recap/illustrated.html
```

网页支持点击缩略图或用左右键切换场景。点月份回看事件。点击章节中的插画可放大，按 Esc 退出。月度双柱图对应 activity 的会话数，环形图按项目事件的阶段计算，不表示项目完成率。
