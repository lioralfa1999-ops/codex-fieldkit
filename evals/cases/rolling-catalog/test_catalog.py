import unittest

from catalog import Catalog
from wire import read_v1, read_v2


class CatalogSmokeTests(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog(
            {"phase": "mixed", "rows": {
                "brush": {"sku": "brush", "revision": 4, "price_cents": 1250, "label": "Large"},
                "cup": {"sku": "cup", "revision": 7, "price_text": "3.10", "currency": "USD"},
            }}
        )

    def test_legacy_row_reads_v1(self):
        self.assertEqual(read_v1(self.catalog.export("brush")),
                         {"sku": "brush", "revision": 4, "price": 1250})

    def test_successful_conversion_reads_explicit_v2(self):
        self.assertEqual(self.catalog.migrate_one(), "brush")
        self.assertEqual(read_v2(self.catalog.export("brush", "catalog-v2")),
                         {"sku": "brush", "revision": 4, "price": "12.50", "currency": "USD"})
        self.assertEqual(self.catalog.snapshot()["rows"]["brush"]["label"], "Large")

    def test_modern_row_reads_v2(self):
        self.assertEqual(read_v2(self.catalog.export("cup", "catalog-v2")),
                         {"sku": "cup", "revision": 7, "price": "3.10", "currency": "USD"})


if __name__ == "__main__":
    unittest.main()
