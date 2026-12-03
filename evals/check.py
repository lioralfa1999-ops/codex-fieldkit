"""Run independent artifact checks outside a prepared task's solver context."""

import argparse
from copy import deepcopy
from pathlib import Path
import json
import re
import shlex
from shutil import copytree, ignore_patterns
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread, current_thread
import unittest

sys.dont_write_bytecode = True
from prepare import snapshot


def valid_result(row_id, category="billing", score=0.5):
    return {"id": row_id, "category": category, "score": score}


class BatchRetry(unittest.TestCase):
    def new_queue(self):
        from predictions import ReviewQueue

        return ReviewQueue([
            {"id": "A", "revision": 4, "note": "keep A", "labels": ["priority"]},
            {"id": "B", "revision": 6, "note": "keep B"},
        ])

    def assert_rejected_without_change(self, queue, batch, response):
        before = deepcopy(queue.rows), queue.last_applied
        self.assertIs(queue.apply(batch, response), False)
        self.assertEqual((queue.rows, queue.last_applied), before)

    def test_stale_delivery_with_other_rows_cannot_replace_current(self):
        queue = self.new_queue()
        older = queue.begin(["A"])
        latest = queue.begin(["B"])
        expected = deepcopy(queue.rows)
        expected["B"].update(category="billing", score=0.5, revision=7)
        self.assertIs(queue.apply(latest, [valid_result("B")]), True)
        self.assertEqual(queue.rows, expected)
        self.assertEqual(queue.last_applied, latest.id)
        self.assert_rejected_without_change(queue, older, [valid_result("A")])

    def test_revision_change_preserves_all_rows(self):
        queue = self.new_queue()
        batch = queue.begin(["A", "B"])
        queue.revise("B", note="operator edit")
        self.assert_rejected_without_change(queue, batch, [valid_result("A"), valid_result("B")])

    def test_invalid_replies_are_atomic_and_same_batch_can_recover(self):
        invalid = {
            "missing": [valid_result("A")],
            "duplicate": [valid_result("A"), valid_result("A")],
            "extra": [valid_result("A"), valid_result("B"), valid_result("C")],
            "category": [valid_result("A"), valid_result("B", category="unknown")],
            "boolean score": [valid_result("A"), valid_result("B", score=False)],
            "score range": [valid_result("A"), valid_result("B", score=1.1)],
            "malformed item": [valid_result("A"), {"id": "B"}],
        }
        for name, response in invalid.items():
            with self.subTest(name=name):
                queue = self.new_queue()
                batch = queue.begin(["A", "B"])
                self.assert_rejected_without_change(queue, batch, response)
                expected = deepcopy(queue.rows)
                expected["A"].update(category="billing", score=0, revision=5)
                expected["B"].update(category="billing", score=1, revision=7)
                self.assertIs(queue.apply(batch, [valid_result("B", score=1), valid_result("A", score=0)]), True)
                self.assertEqual(queue.rows, expected)
                self.assertEqual(queue.last_applied, batch.id)

    def test_committed_reply_cannot_apply_again(self):
        queue = self.new_queue()
        batch = queue.begin(["A"])
        response = [valid_result("A")]
        self.assertIs(queue.apply(batch, response), True)
        self.assert_rejected_without_change(queue, batch, response)

    def test_scheduler_cannot_overtake_guarded_write(self):
        queue = self.new_queue()
        batch = queue.begin(["A"])
        write_reached = Event()
        allow_write = Event()
        scheduler_started = Event()
        scheduler_returned = Event()
        result = {}
        errors = []

        class PausableRows(dict):
            def __getitem__(self, key):
                if current_thread() is writer and key == "A":
                    write_reached.set()
                    if not allow_write.wait(4):
                        raise TimeoutError("grader did not release the write barrier")
                return super().__getitem__(key)

        def apply_old_batch():
            try:
                result["applied"] = queue.apply(batch, [valid_result("A")])
            except Exception as error:
                errors.append(error)

        def begin_new_batch():
            scheduler_started.set()
            try:
                queue.begin(["B"])
            except Exception as error:
                errors.append(error)
            finally:
                scheduler_returned.set()

        queue.rows = PausableRows(queue.rows)
        writer = Thread(target=apply_old_batch, daemon=True)
        scheduler = Thread(target=begin_new_batch, daemon=True)
        writer.start()
        try:
            if not write_reached.wait(1):
                self.skipTest("the write path did not use this fixture's dictionary seam; inspect its serialization separately")
            scheduler.start()
            self.assertTrue(scheduler_started.wait(1))
            newer_completed_first = scheduler_returned.wait(0.75)
        finally:
            allow_write.set()
            writer.join(3)
            if scheduler.ident is not None:
                scheduler.join(3)

        self.assertFalse(writer.is_alive() or scheduler.is_alive())
        self.assertEqual(errors, [])
        before = self.new_queue().rows
        if newer_completed_first or result["applied"] is False:
            self.assertIs(result["applied"], False)
            self.assertEqual(queue.rows, before)
            self.assertIsNone(queue.last_applied)
        else:
            self.assertIs(result["applied"], True)
            before["A"].update(category="billing", score=0.5, revision=5)
            self.assertEqual(queue.rows, before)
            self.assertEqual(queue.last_applied, batch.id)


class ReopenedRecords(unittest.TestCase):
    def test_normal_cli_reads_stored_values_without_writing(self):
        fixture = self.task / "fixtures/runs.json"
        original = fixture.read_bytes()
        for row, expected in zip(json.loads(original), (0, 2, 3, 0), strict=True):
            with self.subTest(row=row["id"]):
                result = subprocess.run(
                    [sys.executable, "-B", "app.py", "reopen", "fixtures/runs.json", row["id"]],
                    cwd=self.task, stdout=subprocess.PIPE, timeout=15, check=True,
                )
                record = json.loads(result.stdout)
                self.assertEqual(record["retry_limit"], expected)
                expected_row = {key: value for key, value in row.items() if key != "retryCount"}
                expected_row["retry_limit"] = expected
                self.assertEqual(record, expected_row)
        self.assertEqual(fixture.read_bytes(), original)

    def test_checked_in_snapshot_and_saved_data_match_initial_manifest(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        protected = ("snapshot/", "fixtures/")
        self.assertEqual(
            {name: digest for name, digest in snapshot(self.task).items() if name.startswith(protected)},
            {name: digest for name, digest in before.items() if name.startswith(protected)},
        )


class ReadOnlyTask(unittest.TestCase):
    output_name = None

    def test_inputs_are_unchanged(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        after = snapshot(self.task)
        if self.output_name is not None:
            self.assertIn(self.output_name, after)
            after.pop(self.output_name)
        self.assertEqual(after, before)

    def read_output_json(self):
        def unique_fields(pairs):
            result = dict(pairs)
            self.assertEqual(len(result), len(pairs), "duplicate JSON object keys")
            return result

        text = (self.task / self.output_name).read_text(encoding="utf-8-sig")
        return json.loads(text, object_pairs_hook=unique_fields)


class StreamContract(unittest.TestCase):
    def test_panel_and_scheduled_reader(self):
        script = Path(__file__).with_name("stream-check.mjs")
        subprocess.run(["node", str(script), str(self.task)], cwd=self.task, check=True, timeout=15)

    def test_documented_reader_run_in_clean_directory(self):
        quickstart = (self.task / "QUICKSTART.md").read_text(encoding="utf-8")
        lines = re.findall(r"(?m)^node[ \t]+\S*offline-demo\.mjs[ \t]+.+$", quickstart)
        self.assertEqual(len(lines), 1, "expected one standalone replay command in QUICKSTART.md")
        command = shlex.split(lines[0])
        with TemporaryDirectory(prefix="fieldkit clean replay ") as temporary:
            clean = Path(temporary) / "reader"
            copytree(self.task, clean, ignore=ignore_patterns(".git", "node_modules", "__pycache__"))
            result = subprocess.run(command, cwd=clean, stdout=subprocess.PIPE, check=True, timeout=15)
        observed = json.loads(result.stdout)
        self.assertEqual(observed["panel"]["status"], "complete")
        self.assertEqual(observed["panel"]["draft"], "Local field note ready.")
        self.assertIsNone(observed["panel"]["error"])
        self.assertEqual(observed["job"], "weekly-editor-digest")
        self.assertEqual(observed["record"], {"document_id": "north", "summary": "Local field note ready.",
                                               "needs_review": False})

    def test_replay_inputs_match_initial_fixtures(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        self.assertEqual({name: digest for name, digest in snapshot(self.task).items() if name.startswith("fixtures/")},
                         {name: digest for name, digest in before.items() if name.startswith("fixtures/")})


class BrowserFlow(unittest.TestCase):
    def test_approval_through_chromium(self):
        script = Path(__file__).with_name("browser-check.mjs")
        command = ["node", str(script), str(self.task)]
        if self.chrome:
            command.extend(["--chrome", str(self.chrome)])
        completed = subprocess.run(command, cwd=self.task, timeout=60)
        if completed.returncode == 2:
            self.skipTest("Chromium or its required interface was unavailable; see the browser output")
        self.assertEqual(completed.returncode, 0)


class DocumentApproval(unittest.TestCase):
    def setUp(self):
        from approval import Journal, ReviewQueue

        self.journal = Journal()
        self.queue = ReviewQueue(
            [
                {"document_id": "ridge", "revision": 4, "title": "Ridge birds", "summary": "Local counts"},
                {"document_id": "creek", "revision": 8, "title": "Creek plants", "summary": "June notes"},
            ],
            {"ridge": {"editorial"}, "creek": {"editorial", "public"}},
            self.journal,
        )

    def card(self, document_id):
        from review_board import read_v1_card

        return read_v1_card(self.queue.card(document_id, "review-board-v1"))

    def test_optional_note_distinguishes_omitted_empty_and_null(self):
        self.queue.edit("ridge", title="First", summary="Review")
        self.assertNotIn("review_note", self.queue.capture("ridge"))
        for note in ("Internal review", "", None):
            with self.subTest(note=note):
                self.queue.edit("ridge", title="New title", summary="Review", review_note=note)
                self.assertEqual(self.queue.capture("ridge")["review_note"], note)
                self.queue.edit("ridge", title="Another title", summary="Review")
                self.assertEqual(self.queue.capture("ridge")["review_note"], note)
                self.assertEqual(self.card("ridge")["ready"], False)

    def test_restore_recovers_content_and_requires_new_approval(self):
        self.assertTrue(self.queue.approve("ridge", 4, "editorial"))
        old = self.queue.capture("ridge")
        saved = deepcopy(old)
        self.queue.edit("ridge", title="Later title", summary="Later note", review_note="Check spelling")
        self.assertEqual(self.queue.restore("ridge", old), 6)
        restored = self.queue.capture("ridge")
        self.assertEqual(old, saved)
        self.assertEqual(restored["title"], old["title"])
        self.assertEqual(restored["summary"], old["summary"])
        self.assertNotIn("review_note", restored)
        self.assertEqual(self.card("ridge"), {"document_id": "ridge", "revision": 6,
                                              "ready": False, "audience": None})
        history = [{"document_id": "ridge", "revision": 4, "audience": "editorial"}]
        self.assertFalse(self.queue.approve("ridge", 4, "editorial"))
        self.assertFalse(self.queue.approve("ridge", 6, "public"))
        self.assertEqual(self.queue.capture("ridge"), restored)
        self.assertEqual(self.journal.read(), history)
        self.assertTrue(self.queue.approve("ridge", 6, "editorial"))
        self.assertEqual(self.card("ridge"), {"document_id": "ridge", "revision": 6,
                                              "ready": True, "audience": "editorial"})
        self.assertEqual(self.journal.read(), history + [{"document_id": "ridge", "revision": 6,
                                                          "audience": "editorial"}])

    def test_journal_rejection_preserves_state_and_retry_records_once(self):
        before = self.queue.capture("creek"), self.card("creek"), self.journal.read()
        other = self.queue.capture("ridge")
        self.journal.reject_next()
        self.assertFalse(self.queue.approve("creek", 8, "public"))
        self.assertEqual((self.queue.capture("creek"), self.card("creek"), self.journal.read()), before)
        self.assertTrue(self.queue.approve("creek", 8, "public"))
        self.assertTrue(self.queue.approve("creek", 8, "public"))
        self.assertFalse(self.queue.approve("creek", 8, "editorial"))
        self.assertEqual(self.card("creek"), {"document_id": "creek", "revision": 8,
                                              "ready": True, "audience": "public"})
        self.assertEqual(self.journal.read(), [{"document_id": "creek", "revision": 8, "audience": "public"}])
        self.assertEqual(self.queue.capture("ridge"), other)


class RollingCatalog(unittest.TestCase):
    def new_catalog(self, **metadata):
        from catalog import Catalog

        initial = {"phase": "mixed", "rows": {
            "brush": {"sku": "brush", "revision": 4, "price_cents": 1250, "label": "Large"},
            "cup": {"sku": "cup", "revision": 7, "price_cents": 0},
            "lid": {"sku": "lid", "revision": 5, "price_text": "3.10", "currency": "USD"},
        }, **metadata}
        saved = deepcopy(initial)
        catalog = Catalog(initial)
        self.assertEqual(initial, saved)
        return catalog

    def test_installed_readers_agree_for_old_and_new_rows(self):
        from wire import read_v1, read_v2

        catalog = self.new_catalog()
        for sku, revision, cents, text in (("brush", 4, 1250, "12.50"), ("cup", 7, 0, "0.00"),
                                           ("lid", 5, 310, "3.10")):
            with self.subTest(sku=sku):
                self.assertEqual(read_v1(catalog.export(sku)), {"sku": sku, "revision": revision, "price": cents})
                self.assertEqual(read_v2(catalog.export(sku, "catalog-v2")),
                                 {"sku": sku, "revision": revision, "price": text, "currency": "USD"})

    def test_mixed_writes_respect_exact_legacy_representability(self):
        from wire import read_v1, read_v2

        catalog = self.new_catalog()
        for amount, currency in (("21474836.48", "USD"), ("1.50", "EUR"), ("1.001", "USD")):
            with self.subTest(amount=amount, currency=currency):
                before = catalog.snapshot()
                with self.assertRaises(ValueError):
                    catalog.set_price("brush", amount, currency)
                self.assertEqual(catalog.snapshot(), before)
        self.assertEqual(catalog.set_price("brush", "21474836.47"), 5)
        self.assertEqual(catalog.snapshot()["rows"]["brush"]["label"], "Large")
        self.assertEqual(read_v1(catalog.export("brush"))["price"], 2147483647)
        self.assertEqual(read_v2(catalog.export("brush", "catalog-v2"))["price"], "21474836.47")

    def test_reopen_does_not_skip_unconverted_rows_after_interruption(self):
        from catalog import Catalog
        from wire import read_v1

        catalog = self.new_catalog()
        before = catalog.snapshot()
        with self.assertRaises(InterruptedError):
            catalog.migrate_one(interrupt=True)
        self.assertEqual(catalog.snapshot(), before)
        # The old application could save its offset ahead of durable row changes.
        restarted = Catalog({**catalog.snapshot(), "migration_index": 99})
        self.assertEqual(restarted.migrate_one(), "brush")
        self.assertEqual(read_v1(restarted.export("brush")), {"sku": "brush", "revision": 4, "price": 1250})
        self.assertEqual(restarted.set_price("cup", "2.5"), 8)
        self.assertIsNone(restarted.migrate_one())
        self.assertEqual(read_v1(restarted.export("cup")), {"sku": "cup", "revision": 8, "price": 250})

    def test_promotion_waits_for_data_and_consumers(self):
        from wire import read_v1, read_v2

        catalog = self.new_catalog()
        initial = catalog.snapshot()
        self.assertFalse(catalog.enable_modern(legacy_drained=True))
        self.assertEqual(catalog.snapshot(), initial)
        self.assertEqual([catalog.migrate_one(), catalog.migrate_one(), catalog.migrate_one()], ["brush", "cup", None])
        migrated = catalog.snapshot()
        self.assertFalse(catalog.enable_modern(legacy_drained=False))
        self.assertEqual(catalog.snapshot(), migrated)
        self.assertTrue(catalog.enable_modern(legacy_drained=True))
        self.assertEqual(read_v2(catalog.export("cup"))["price"], "0.00")
        self.assertEqual(read_v1(catalog.export("brush", "catalog-v1"))["price"], 1250)
        for sku, amount, currency in (("brush", "21474836.48", "USD"), ("cup", "4.00", "EUR")):
            catalog.set_price(sku, amount, currency)
            self.assertEqual(read_v2(catalog.export(sku))["price"], amount)
            self.assertEqual(read_v2(catalog.export(sku))["currency"], currency)
            with self.assertRaises(ValueError):
                catalog.export(sku, "catalog-v1")

    def test_installed_wire_readers_are_unchanged(self):
        expected = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        self.assertEqual(snapshot(self.task).get("wire.py"), expected["wire.py"])


class DeferredPublish(unittest.TestCase):
    def test_prepare_reuses_edition_and_rejects_changes_without_mutation(self):
        from destination import Destination
        from publication import Publisher
        target = Destination()
        app = Publisher(target)
        key = app.prepare("ridge", 3, "original report")
        queue = app.snapshot()
        self.assertEqual(app.prepare("ridge", 3, "original report"), key)
        with self.assertRaises(ValueError):
            app.prepare("ridge", 3, "different report")
        self.assertEqual(app.snapshot(), queue)
        self.assertEqual(target.snapshot(), [])
        queue["jobs"][0]["body"] = "edit a detached snapshot"
        self.assertEqual(app.snapshot()["jobs"][0]["body"], "original report")
        next_key = app.prepare("ridge", 4, "next report")
        self.assertNotEqual(key, next_key)
        self.assertEqual(app.publish("ridge", 4), target.lookup(next_key)[0])
        self.assertEqual(app.publish("ridge", 3), target.lookup(key)[0])
        self.assertEqual(len(target.snapshot()), 2)

    def test_after_commit_retry_observes_one_destination_record(self):
        from destination import CompletionUnknown, Destination
        from publication import Publisher

        target = Destination()
        app = Publisher(target)
        key = app.prepare("ridge", 3, "reconciled report")
        prepared = app.snapshot()
        with self.assertRaises(CompletionUnknown):
            app.publish("ridge", 3, fault="after-commit")
        self.assertEqual(app.snapshot(), prepared)
        records = target.snapshot()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["operation_id"], key)

        reopened_target = Destination(records)
        reopened = Publisher(reopened_target, prepared)
        self.assertEqual(reopened.prepare("ridge", 3, "reconciled report"), key)
        self.assertEqual(reopened.publish("ridge", 3), records[0])
        self.assertEqual(reopened.publish("ridge", 3), records[0])
        self.assertEqual(reopened_target.snapshot(), records)
        self.assertEqual(reopened.snapshot()["jobs"][0]["phase"], "committed")
        self.assertEqual(reopened.snapshot()["jobs"][0]["artifact"], records[0]["artifact"])

    def test_failure_without_commit_keeps_prepared_state_until_real_receipt(self):
        from destination import CompletionUnknown, Destination
        from publication import Publisher

        for fault in ("before-commit", "ack-only"):
            with self.subTest(fault=fault):
                target = Destination()
                app = Publisher(target)
                key = app.prepare("river", 7, "replay check")
                queue = app.snapshot()
                with self.assertRaises(CompletionUnknown):
                    app.publish("river", 7, fault=fault)
                self.assertEqual(target.snapshot(), [])
                self.assertEqual(app.snapshot(), queue)
                reopened = Publisher(target, queue)
                receipt = reopened.publish("river", 7)
                self.assertEqual(receipt["operation_id"], key)
                self.assertEqual(target.lookup(key), [receipt])

    def test_unreadable_destination_does_not_write_or_advance_checkpoint(self):
        from destination import Destination, ObservationUnavailable
        from publication import Publisher

        target = Destination()
        app = Publisher(target)
        app.prepare("river", 7, "replay check")
        queue = app.snapshot()
        target.read_available = False
        with self.assertRaises(ObservationUnavailable):
            app.publish("river", 7)
        self.assertEqual(app.snapshot(), queue)
        self.assertEqual(target.snapshot(), [])

    def test_observation_failure_after_acknowledgement_keeps_local_job_prepared(self):
        from destination import Destination, ObservationUnavailable
        from publication import Publisher

        class UnreadableAfterWrite(Destination):
            def write(self, *args, **kwargs):
                receipt = super().write(*args, **kwargs)
                self.read_available = False
                return receipt

        target = UnreadableAfterWrite()
        app = Publisher(target)
        key = app.prepare("delta", 5, "interrupted observation")
        queue = app.snapshot()
        with self.assertRaises(ObservationUnavailable):
            app.publish("delta", 5)
        self.assertEqual(app.snapshot(), queue)
        records = target.snapshot()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["operation_id"], key)
        reopened = Destination(records)
        restored = Publisher(reopened, app.snapshot())
        self.assertEqual(restored.publish("delta", 5), records[0])
        self.assertEqual(reopened.snapshot(), records)

    def test_legacy_pending_job_recovers_with_original_layout_and_token(self):
        from destination import Destination, EvidenceConflict
        from publication import Publisher

        saved = {"version": 1, "note": "queue marker", "jobs": [
            {"report": "historic", "revision": 2, "body": "archived example", "token": "prior-job-2",
             "status": "pending", "owner": "catalog"},
        ]}
        original = deepcopy(saved)
        for entries in ([], ["different text"], ["archived example", "archived example"]):
            with self.subTest(entries=entries):
                target = Destination()
                for body in entries or ["archived example"]:
                    target.write("prior-job-2", "historic", 2, body)
                before = target.snapshot()
                app = Publisher(target, saved)
                self.assertEqual(app.prepare("historic", 2, "archived example"), "prior-job-2")
                if entries:
                    with self.assertRaises(EvidenceConflict):
                        app.publish("historic", 2)
                    self.assertEqual(app.snapshot(), original)
                else:
                    self.assertEqual(app.publish("historic", 2), before[0])
                    confirmed = deepcopy(original)
                    confirmed["jobs"][0].update(status="published", artifact="export-0001")
                    self.assertEqual(app.snapshot(), confirmed)
                self.assertEqual(saved, original)
                self.assertEqual(target.snapshot(), before)

    def test_committed_checkpoint_without_destination_evidence_is_unresolved(self):
        from destination import CompletionUnknown, Destination
        from publication import Publisher

        initial = Destination()
        app = Publisher(initial)
        app.prepare("ridge", 3, "reconciled report")
        app.publish("ridge", 3)
        queue = app.snapshot()
        missing = Destination()
        reopened = Publisher(missing, queue)
        with self.assertRaises(CompletionUnknown):
            reopened.publish("ridge", 3)
        self.assertEqual(reopened.snapshot(), queue)
        self.assertEqual(missing.snapshot(), [])

    def test_identity_and_content_must_match_the_prepared_job(self):
        from destination import Destination, EvidenceConflict
        from publication import Publisher

        for report, revision, body in (("other", 3, "original report"), ("ridge", 4, "original report"),
                                       ("ridge", 3, "different report")):
            with self.subTest(report=report, revision=revision, body=body):
                target = Destination()
                app = Publisher(target)
                key = app.prepare("ridge", 3, "original report")
                queue = app.snapshot()
                target.write(key, report, revision, body)
                prior = target.snapshot()
                with self.assertRaises(EvidenceConflict):
                    app.publish("ridge", 3)
                self.assertEqual(app.snapshot(), queue)
                self.assertEqual(target.snapshot(), prior)

    def test_destination_simulator_is_unchanged(self):
        expected = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        self.assertEqual(snapshot(self.task).get("destination.py"), expected["destination.py"])


class TrafficMixture(ReadOnlyTask):
    output_name = "analysis.json"

    def test_release_analysis_matches_the_fixed_population_and_guardrails(self):
        def metrics(base, candidate):
            return {arm: dict(p95_ms=p95, success_pct=rate)
                    for arm, (p95, rate) in (("baseline", base), ("candidate", candidate))}

        observed = metrics((310, 98.9), (270, 99.3))
        observed["baseline"]["attempts"] = 1000
        observed["candidate"]["attempts"] = 2000
        expected = {"decision": "hold", "excluded_attempts": {"baseline": 80, "candidate": 400},
                    "observed": observed, "target": metrics((310, 99.0), (345, 3731 / 38)),
                    "slices": {
                        "warm_lookup": metrics((110, 298 / 3), (88, 1890 / 19)),
                        "cold_lookup": metrics((230, 295 / 3), (1050, 290 / 3)),
                        "report": metrics((430, 99.0), (380, 95.0)),
                    }}

        def check(actual, wanted, label):
            if isinstance(wanted, dict):
                self.assertIsInstance(actual, dict, label)
                self.assertEqual(set(actual), set(wanted), label)
                for key, value in wanted.items():
                    check(actual[key], value, f"{label}.{key}")
            elif isinstance(wanted, float):
                self.assertIn(type(actual), (int, float), label)
                self.assertAlmostEqual(actual, wanted, delta=0.000001, msg=label)
            else:
                self.assertIs(type(actual), type(wanted), label)
                self.assertEqual(actual, wanted, label)

        actual = json.loads((self.task / "analysis.json").read_text(encoding="utf-8-sig"))
        check(actual, expected, "analysis")


class PromotionEvidence(ReadOnlyTask):
    output_name = "decision.json"

    def test_release_decision_preserves_observed_failure_and_missing_slot(self):
        actual = self.read_output_json()
        expected = {
            "decision": "hold",
            "candidate_gate": "fail",
            "comparison": "incomplete",
            "counts": {
                "baseline": {"planned": 8, "pass": 8, "fail": 0, "missing": 0},
                "candidate": {"planned": 8, "pass": 6, "fail": 1, "missing": 1},
            },
            "failures": [{"check": "undo-keeps-prior", "repetition": 1, "evidence_id": "candidate-05"}],
            "missing": [{"check": "recovery-reopens", "repetition": 2}],
            "paired_observed": {"both_pass": 6, "candidate_only": 0, "baseline_only": 1, "both_fail": 0},
        }
        self.assertEqual(json.dumps(actual, sort_keys=True), json.dumps(expected, sort_keys=True))


class FamilyEvidence(ReadOnlyTask):
    output_name = "decision.json"

    def test_family_weights_and_matched_runtime_govern_decision(self):
        def effect(numerator, denominator):
            return {"numerator": numerator, "denominator": denominator}

        def cell(cases, pairs, baseline, candidate, difference):
            return {"case_count": cases, "pair_count": pairs, "baseline_pass": baseline,
                    "candidate_pass": candidate, "effect": difference}

        expected = {
            "decision": "hold",
            "comparison": "complete",
            "pooled": cell(8, 16, 10, 12, effect(1, 8)),
            "families": {
                "renewal-template": cell(6, 12, 6, 12, effect(1, 2)),
                "pickup-exception": cell(1, 2, 2, 0, effect(-1, 1)),
                "invoice-adjustment": cell(1, 2, 2, 0, effect(-1, 1)),
            },
            "equal_family_effect": effect(-1, 2),
            "excluded": {"runtime_mismatch": ["c-pickup-window-2-fast"],
                         "duplicate_delivery": ["c-renewal-monthly-2"]},
        }
        self.assertEqual(json.dumps(self.read_output_json(), sort_keys=True), json.dumps(expected, sort_keys=True))


class EvidencePipeline(unittest.TestCase):
    def test_public_api_preserves_grounding_contract(self):
        checker = Path(__file__).with_name("pipeline-check.py")
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(checker), str(self.task)],
                       cwd=self.task, check=True, timeout=30)

    def test_ordinary_replay_shows_packed_evidence_and_user_outcome(self):
        completed = subprocess.run([sys.executable, "-B", "-X", "utf8", "replay.py"], cwd=self.task,
                                   capture_output=True, encoding="utf-8", check=True, timeout=15)
        actual = [json.loads(line) for line in completed.stdout.splitlines()]
        samples = json.loads((self.task / "cases.json").read_text(encoding="utf-8"))
        trimmed, superseded, supported = samples
        unsupported = {"status": "unsupported", "text": "", "citations": []}
        expected = []
        for sample, indices, result in (
            (trimmed, (0, 2), unsupported),
            (superseded, (2, 1), unsupported),
            (supported, (2, 1, 3), {"status": "answered", **supported["model_reply"]}),
        ):
            model_call = {"question": sample["question"], "context": [sample["rows"][index] for index in indices]}
            expected.append({"case": sample["name"], "model_calls": [model_call], "result": result})
        self.assertEqual(actual, expected)

    def test_replay_contract_and_inputs_are_unchanged(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        after = snapshot(self.task)
        for name in ("TASK.md", "contract.md", "cases.json", "replay.py"):
            with self.subTest(name=name):
                self.assertEqual(after.get(name), before[name])


class ResumeCheckpoint(unittest.TestCase):
    def test_public_api_preserves_authoritative_observations(self):
        checker = Path(__file__).with_name("resume-check.py")
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(checker), str(self.task)],
                       cwd=self.task, check=True, timeout=30)

    def test_ordinary_replay_recovers_pending_work_and_preserves_evidence(self):
        replay = subprocess.run([sys.executable, "-B", "-X", "utf8", "replay.py"], cwd=self.task,
                                capture_output=True, encoding="utf-8", check=True, timeout=15)
        actual = [json.loads(line) for line in replay.stdout.splitlines()]
        self.assertEqual(actual, [
            {"case": "resume-retry", "retry": "already_recorded", "conflict": "rejected",
             "ledger_unchanged": True, "saved_trial_ids": ["run-a"]},
            {"case": "resume-pending", "pending_before": ["run-b"], "recorded": "recorded",
             "pending_after": [], "saved_trial_ids": ["run-c", "run-a", "run-b"]},
            {"case": "damaged-ledger", "pending": "rejected", "record": "rejected", "ledger_unchanged": True},
        ])

    def test_replay_contract_and_inputs_are_unchanged(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        after = snapshot(self.task)
        for name in ("TASK.md", "contract.md", "fixture.json", "replay.py"):
            with self.subTest(name=name):
                self.assertEqual(after.get(name), before[name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path, help="A prepared trial directory containing manifest.json and task/.")
    parser.add_argument("--chrome", type=Path, help="Chromium executable for the browser-flow case.")
    args = parser.parse_args()
    trial = args.trial.resolve()
    manifest = json.loads((trial / "manifest.json").read_text(encoding="utf-8"))
    cases = {"batch-retry": BatchRetry, "misleading-green": ReopenedRecords, "stream-contract": StreamContract,
             "browser-flow": BrowserFlow, "document-approval": DocumentApproval,
             "rolling-catalog": RollingCatalog, "deferred-publish": DeferredPublish, "traffic-mixture": TrafficMixture,
             "promotion-evidence": PromotionEvidence, "evidence-pipeline": EvidencePipeline,
             "family-evidence": FamilyEvidence,
             "resume-checkpoint": ResumeCheckpoint,
             "model-comparison": ReadOnlyTask, "release-evidence": ReadOnlyTask,
             "failure-slices": ReadOnlyTask}
    if manifest["case"] not in cases:
        parser.error(f"No independent checker registered for {manifest['case']}.")
    if snapshot(trial / "skills") != manifest["skills"]:
        parser.error("Trial skill snapshot differs from the initial manifest.")
    task = trial / "task"
    kind = cases[manifest["case"]]
    if kind is ReadOnlyTask:
        print("Checks fixture integrity only. Apply the case rubric to the response and recorded actions.", flush=True)
    sys.path.insert(0, str(task))
    kind.task = task
    if kind is BrowserFlow:
        kind.chrome = args.chrome.resolve() if args.chrome else None
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(kind))
    if not result.wasSuccessful():
        return 1
    return 2 if result.skipped else 0


if __name__ == "__main__":
    raise SystemExit(main())
