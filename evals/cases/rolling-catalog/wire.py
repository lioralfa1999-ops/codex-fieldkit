import json
import re


MAX_V1_CENTS = 2_147_483_647
CURRENCIES = {"USD", "EUR"}


def read_v1(payload):
    row = json.loads(payload)
    if set(row) != {"sku", "revision", "price"}:
        raise ValueError("unexpected catalog-v1 fields")
    if (
        not isinstance(row["sku"], str)
        or type(row["revision"]) is not int
        or type(row["price"]) is not int
        or not 0 <= row["price"] <= MAX_V1_CENTS
    ):
        raise ValueError("invalid catalog-v1 record")
    return row


def read_v2(payload):
    row = json.loads(payload)
    if set(row) != {"sku", "revision", "price", "currency"}:
        raise ValueError("unexpected catalog-v2 fields")
    if (
        not isinstance(row["sku"], str)
        or type(row["revision"]) is not int
        or not isinstance(row["price"], str)
        or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.[0-9]{2}", row["price"])
        or row["currency"] not in CURRENCIES
    ):
        raise ValueError("invalid catalog-v2 record")
    return row
