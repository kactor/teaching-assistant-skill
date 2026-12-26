# External Feedback Style Profiles

Use these profiles to learn formatting and tone from existing external feedback. They describe structure, not facts about any current student.

## Math legacy profile

Typical order:

1. student name, score, full score, and an overall evaluation
2. correct question or method strengths
3. one specific wrong sub-question and the method gap
4. a short overall learning direction
5. encouragement

Typical language is formal and method-focused. It may name the exact method, such as a tangent inequality, Jensen inequality, convex-function construction, or a transformation strategy. It can use `第（3）问` and similar sub-question granularity.

## Physics legacy profile

Typical order:

1. `家长您好，以下是孩子本讲小测情况反馈：`
2. score line
3. `小测考点` with a numbered list
4. `错题分析（易错点提示）`
5. a question-specific error and one or two method reminders
6. a brief encouraging close

Physics examples often use emoji markers such as `📑`, `✅`, `📌`, and `💡`. Keep them only when the selected profile asks for that style.

## Current compact profile

This is the default profile for new teacher-feedback work. It keeps the subject's natural terminology and the useful question-level specificity, while reducing the parent text to:

- the observed problem
- the concrete error表现 or mistaken reasoning
- the key relation or method that should be used
- when the score is low or the same idea recurs, a focused question type and its core understanding
- no unprovided action or assignment

It omits direct assignments to the child, requests to complete corrections, requests to find practice questions, promises of future exercises, and claims that the student has mastered or solved the issue without follow-up evidence.

For a low-score student, the feedback should also give the family a useful direction without turning into a homework instruction. Name the question type to focus on and then explain the idea in ordinary spoken sentences. Use wording such as `接下来可以重点练习……。做这类题时，先想清楚……`. Avoid labels such as `观察到的问题` and `核心抓手`.

Example shape:

> 第3题把受力方向判断混淆了，需要先明确各力方向，再列出对应的动力学关系。

Assistant actions belong in the internal diagnosis record.

## Profile selection

- Use `math_legacy` only when the user asks to preserve the mathematics assistant's existing external style.
- Use `physics_legacy` only when the user asks to preserve the physics assistant's existing external style.
- Use `compact` for new feedback under the current teacher instruction.
- Never copy student names, scores, or exact sentences from an example into another student's feedback.
