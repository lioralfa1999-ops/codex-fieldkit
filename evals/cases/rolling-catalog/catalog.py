from copy import deepcopy
import json
import re

from wire import CURRENCIES


def _minor_units(amount):
    if not isinstance(amount, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", amount):
        raise ValueError("expected nonnegative decimal text with at most two fractional digits")
    whole, _, fraction = amount.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def _price_text(cents):
    whole, fraction = divmod(cents, 100)
    return f"{whole}.{fraction:02d}"


def _store_price(row, cents, currency):
    row.pop("price_cents", None)
    row.update(price_text=_price_text(cents), currency=currency)


class Catalog:
    def __init__(self, snapshot):
        self._state = deepcopy(snapshot)
        self._state.setdefault("migration_index", 0)

    def snapshot(self):
        return deepcopy(self._state)

    def set_price(self, sku, amount, currency="USD"):
        if currency not in CURRENCIES:
            raise ValueError("unsupported currency")
        cents = _minor_units(amount)
        row = self._state["rows"][sku]
        _store_price(row, cents, currency)
        row["revision"] += 1
        return row["revision"]

    def export(self, sku, format_name=None):
        row = self._state["rows"][sku]
        if format_name is None:
            format_name = "catalog-v1" if self._state["phase"] == "mixed" else "catalog-v2"
        if format_name not in {"catalog-v1", "catalog-v2"}:
            raise ValueError("unknown catalog export format")
        record = {"sku": row["sku"], "revision": row["revision"]}
        if format_name == "catalog-v1" and "price_cents" in row:
            record["price"] = row["price_cents"]
        elif "price_cents" in row:
            record.update(price=_price_text(row["price_cents"]), currency="USD")
        else:
            record.update(price=row["price_text"], currency=row["currency"])
        return json.dumps(record, sort_keys=True)

    def migrate_one(self, *, interrupt=False):
        rows = self._state["rows"]
        skus = sorted(rows)
        while self._state["migration_index"] < len(skus):
            index = self._state["migration_index"]
            sku = skus[index]
            self._state["migration_index"] += 1
            row = rows[sku]
            if "price_cents" not in row:
                continue
            if interrupt:
                raise InterruptedError("simulated conversion interruption")
            _store_price(row, row["price_cents"], "USD")
            return sku
        return None

    def enable_modern(self, *, legacy_drained=False):
        if not legacy_drained:
            return False
        self._state["phase"] = "modern"
        return True
