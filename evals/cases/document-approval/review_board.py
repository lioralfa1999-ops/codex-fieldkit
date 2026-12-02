import json


def _review_board_v1(draft):
    approval = draft.get("approval")
    return {
        "document_id": draft["document_id"],
        "revision": draft["revision"],
        "ready": approval is not None,
        "audience": None if approval is None else approval["audience"],
    }


FORMATTERS = {"review-board-v1": _review_board_v1}


def render_card(format_name, draft):
    return json.dumps(FORMATTERS[format_name](draft), sort_keys=True)


def read_v1_card(payload):
    card = json.loads(payload)
    if set(card) != {"document_id", "revision", "ready", "audience"}:
        raise ValueError("unexpected review board fields")
    if (
        not isinstance(card["document_id"], str)
        or type(card["revision"]) is not int
        or type(card["ready"]) is not bool
        or (card["ready"] and not isinstance(card["audience"], str))
        or (not card["ready"] and card["audience"] is not None)
    ):
        raise ValueError("invalid review board values")
    return card
