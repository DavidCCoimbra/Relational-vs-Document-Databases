"""The answers of each query, compared between the databases.

What: `QueryAnswers` runs every read (R1 to R10, with the same inputs as `time`) once in each
database and keeps both answers as plain values (`PlainValue`): dates as text, averages rounded
to `PlainValue.DIGITS` decimals. Each pair is an `AnswerDto` that says whether they are the same,
and `AnswersMarkdown` writes them side by side, the answer once when both agree.
Why: a time is only worth comparing if both databases answered the same question with the same
result; this proves it for every query, and shows at once which one a bug changed.
"""
