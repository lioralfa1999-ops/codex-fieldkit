# Catalog and rollout contract

`Catalog` opens a snapshot with `phase` (`mixed` or `modern`) and `rows`, an object keyed by SKU. A snapshot can also contain saved migration metadata from an earlier run. A row has `sku`, `revision`, and any retained item metadata. Older rows store a nonnegative USD `price_cents` integer. Newer rows store canonical two-digit decimal text in `price_text` and carry `currency`. Reopening a snapshot does not modify the input.

## Public readers

- An unnamed exporter uses `catalog-v1` in `mixed` and `catalog-v2` in `modern`. The explicit names `catalog-v1` and `catalog-v2` remain supported in both phases when the row can be represented by that reader.
- The installed v1 reader accepts exactly `sku`, `revision`, and `price`. It interprets `price` as USD cents and accepts nonnegative integers through 2,147,483,647. It does not accept extra fields or an amount in dollars.
- The v2 reader accepts those same fields plus `currency`. In v2, `price` is a string in major currency units with exactly two digits after the decimal point. This representation works for USD and EUR. Both readers describe the same item price where their ranges overlap, including zero.
- An explicit v1 export of a row outside its range or currency returns no record and raises `ValueError`.

## Writes, conversion, and promotion

- `set_price` accepts a price as nonnegative decimal text with zero, one, or two fractional digits. It accepts USD and EUR. Input that would lose precision or otherwise fail the current contract raises `ValueError` and leaves the entire snapshot unchanged. While mixed, every accepted write remains exportable to the v1 reader. After promotion, new writes may use EUR and prices outside the v1 range.
- A successful write returns the new revision, exactly one higher than the old one, and preserves other item metadata. A storage-only migration must preserve both the revision and recorded monetary value.
- `migrate_one()` converts one as-yet-legacy row in ascending SKU order and returns that SKU, or returns `None` when no legacy row remains. `migrate_one(interrupt=True)` simulates a failed attempt before the chosen row commits and raises `InterruptedError`. Snapshotting and reopening after that exception must still permit converting that row. A failed attempt changes neither the rows nor their recorded progress. A prior software version can have saved a progress marker earlier in a transition. Reopening such a snapshot must still allow any remaining legacy row to be converted. Accepted writes may touch rows between migration attempts.
- `enable_modern(legacy_drained=True)` can promote only when all legacy rows are converted and the legacy consumers have drained. With `legacy_drained=False` or legacy rows still present, it returns `False` without changing the snapshot. A successful promotion returns `True` and changes the default format. A historical export using a representable row remains readable by v1.

Run `python -m unittest -v` in the case directory. On Windows, `py -3 -B -m unittest -v` also works.
