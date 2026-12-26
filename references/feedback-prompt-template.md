# Feedback Prompt Template

## Purpose

Use this prompt when a lesson-analysis PDF cannot be parsed reliably with local text extraction tools, but the workbook still needs to be filled from the PDF content.

## When To Use

Use this fallback when:

- extracted PDF text is garbled
- equations or symbols break the text structure
- question boundaries cannot be trusted from local extraction alone

## Prompt

```text
请不要直接帮我填表，这次只帮我总结“根据测试解析 PDF 填写反馈配置表”的稳定工作流，用于后续做成一个可复用的 AI skill。请严格按下面格式输出，尽量结合我们之前已经形成的习惯，不要泛泛而谈。

请输出以下 8 部分：

1. 输入材料清单
说明通常需要哪些输入文件才能完成这项工作。
请区分：
- 必需输入
- 可选输入
- 如果缺失会如何处理

2. 识别讲次与试卷结构的方法
说明你通常如何从 PDF 中判断：
- 讲次/lecture_no
- 总分/full_score
- 有哪些大题
- 哪些题有小题
- 题号应该如何映射到 Excel 键名（如 q1, q1_1）

3. Sheet1 填写规则
请逐项说明：
- lecture_no
- intro_full
- intro_high
- intro_medium
- intro_low
- threshold1
- threshold2
- full_score
每项分别回答：
- 数据来源
- 默认填写规则
- 什么情况下保持原值不动
- 什么情况下需要人工确认

4. Sheet2 填写规则
请说明：
- 每道题/每个小题如何拆分
- 题号与键名如何对应
- 解析文本如何压缩改写
- 哪些内容保留
- 哪些内容删掉
- 如果 PDF 里题号混乱、分页断裂、子题不清楚时怎么处理

5. 输出风格要求
请总结我们之前实际采用的风格，尤其是：
- 开头四档反馈分别是什么语气，特别是满分档和高分档的区别
- 单题解析的句式特点
- 避免出现哪些表达
- 哪些表达是你常用且适合家校沟通的

6. 模板兼容规则
请说明如果用户给了一个已有 Excel 模板，应该如何保证：
- 不改结构
- 不改已有阈值
- 不覆盖已有非空内容
- 只填空白区域
并说明什么情况下允许修改模板内容。

7. 最终交付要求
请说明最终应该交付什么：
- 填好的 .xlsx 文件
- 是否需要另存为新文件
- 文件命名建议
- 提交前检查清单

8. 失败与异常处理
请列出常见异常场景以及默认处理策略，例如：
- PDF 中找不到讲次
- 总分不明确
- 题号和模板对不上
- 一个题解析过长
- 模板字段名和预期不一致

要求：
- 输出要具体、可执行，像操作规范，不要写成泛泛建议
- 优先总结我们之前已经形成的做法
- 如果某些规则你无法确定，请明确标注“需要用户确认”
```

## Extra Prompt

If style examples are also needed, ask for this additional block:

```text
请再额外输出 3 个真实风格示例：
1. 一个 high 档开头反馈
2. 一个 medium 档开头反馈
3. 一个 low 档开头反馈
再输出 3 条单题解析示例：
- 整题示例 1 条
- 小题示例 2 条
要求和我们之前实际表格风格一致。
```

## How To Use The Result

Treat the model output as structured drafting guidance:

1. map it into the current workbook template
2. keep template keys and non-empty values stable
3. still verify numbering and lesson identity against the PDF pages before final delivery
