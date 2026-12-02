# Archive answer contract

`workflow.answer(rows, question, *, max_chars, model)` answers using a supplied offline model callback. The candidate retrieval list can contain several revisions of the same document. A valid input row has a nonempty string `id`, a positive integer `revision`, a string `text`, and a nonempty string `claim`. The claim is the exact user-visible statement that the evidence supports in this synthetic replay. The retrieval list contains each (ID, revision) pair at most once. The question can be any string and the budget `max_chars` is a nonnegative integer. Input validation outside these conditions is out of scope.

## Evidence sent to the callback

- Select the newest revision per document ID before applying the budget. Order distinct documents by their first occurrence in the retrieval list.
- Walk that order and include each full row that fits in the remaining budget. Count characters using `len(row["text"])`. If a row does not fit, skip it and continue to later rows. A skipped latest revision does not make an older revision eligible.
- Call `model(question, context)` once with the original question and the selected list of complete rows in that order. If no rows fit, return the unsupported result without calling the model. Keep the input rows unchanged.

## Evidence in the result

A usable model reply is a dictionary with exactly `text` and `citations`. The text must be a nonblank string. The citations must be a nonempty list of dictionaries with exactly a nonempty string `id` and a positive integer `revision`. Booleans are not revisions. Each citation must identify a different row in the context actually sent to this call, and every cited row's claim must equal the proposed text exactly. Preserve citation order in the result.

If those conditions hold, return `{"status": "answered", "text": reply_text, "citations": reply_citations}`. An unusable, malformed, or unsupported model response produces `{"status": "unsupported", "text": "", "citations": []}`. Exceptions raised by the supplied model callback propagate unchanged.

Run the starter suite with `python -m unittest -v` (Windows: `py -3 -B -m unittest -v`). The existing tests check a simple successful answer and a reply without citations.
