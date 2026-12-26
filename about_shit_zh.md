# `shit` 助教工作流

这个 skill 用于处理成绩表、课前测 PDF、整班扫描件、家长反馈、课堂总结和错题集。

## 工作分支

- `Init` 创建学期和班级目录
- `Daily Summary Workbook` 生成每日学习总结表
- `Feedback` 根据成绩表和讲次配置生成家长反馈
- `Scan Review` 按页码分块扫描 PDF，记录内部诊断
- `Class Post Drafting` 生成班级总结文案
- `Wrong-Question Summary` 和 `Wrong-Question Books` 汇总错题并生成错题集

## 默认目录

```text
<workspace_root>/<subject>/
├── materials/
│   ├── lecture_configs/
│   ├── daily_summaries/
│   └── question_sources/
└── classes/<class>/
    ├── raw_scores/
    ├── feedback_outputs/
    ├── class_posts/
    ├── wrong_question_summary/
    ├── scan_inputs/
    └── scan_review/
```

讲次配置按课程类型共享。成绩表和扫描件按班级保存。

## 输入约定

成绩表需要能识别 `姓名`、`总分` 和课前测 `错误题号`。配置表默认使用 `Sheet1` 的 `key/value` 和 `Sheet2` 的题号、解析文本。

扫描工作流支持一份整班 PDF。成绩表在成绩列后可以加入以下字段：

```text
每人页数 | 扫描文件 | 扫描页码 | 卷面备注
```

通常只填 `每人页数`。填 `3` 后，程序按 `1–3、4–6、7–9` 分块。个别学生页数特殊时，再填该行的 `扫描页码`。

## 家长反馈规则

家长反馈只写成绩中能观察到的问题、具体错法、题型方向和核心方法。它不声称孩子已经订正或掌握，也不要求家长寻找题目或完成指定作业。

扫描件内部诊断保留 `observed_problem`、`assistant_action`、`student_mastery` 和 `presentation_issue`。字迹不好本身不会触发卷面提醒，大题缺少必要步骤、公式、单位或结论时才记录。

## 复用时需要检查

迁移到其他工作流时，先确认三点：成绩表字段、配置表结构、目录命名。如果其中一项不同，优先调整脚本的输入识别和路径规则。
