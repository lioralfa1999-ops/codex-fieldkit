def _unsupported():
    return {"status": "unsupported", "text": "", "citations": []}


def answer(rows, question, *, max_chars, model):
    context = []
    remaining = max_chars
    for row in rows:
        size = len(row["text"])
        if size <= remaining:
            context.append(dict(row))
            remaining -= size

    if not context:
        return _unsupported()

    reply = model(question, context)
    citations = reply.get("citations", [])
    retrieved = {(row["id"], row["revision"]) for row in rows}
    if not citations or any((citation["id"], citation["revision"]) not in retrieved
                            for citation in citations):
        return _unsupported()
    return {"status": "answered", "text": reply["text"], "citations": citations}
