# 设计取舍与资料

| 阅读时的问题 | 设计决定 | 参考依据 |
| --- | --- | --- |
| 第一次进仓库，能不能马上知道它有什么用？ | 从一个读者熟悉的念头写到代码跑通，交代 ChatGPT 和 Codex 两种来源。提供可直接阅读的文件和试跑入口。 | [GitHub · About the repository README file](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| 第一次使用是否需要理解 JSON？ | 先给一条自然语言提示。把手动复现和替换素材放进使用指南，原始记录如何处理始终可见。 | [Nielsen Norman Group · Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/) |
| 一眼看图应该记住什么？ | 如果合计值有唯一峰值，在图表上方写明月份和数量。并列最高时不强选。避免把会话高峰解释成效率或压力。 | [英国国家统计局 · Chart text](https://service-manual.ons.gov.uk/data-visualisation/guidance/chart-text) |
| 两个平台之间能否公平比较？ | 各月两组柱使用同一线性比例和零基线。未知数据不补零。 | [英国国家统计局 · Axes and gridlines](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines) |
| 看不出颜色差异时还能读吗？ | 用工具名、实心与条纹、选中下划线和可读数值补充颜色。项目可点击月份还带圆点。 | [W3C · Understanding Use of Color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) |

设计案例与取舍用于做年报。示例界面、数据与插图均独立制作，与上述机构无合作或背书关系。
