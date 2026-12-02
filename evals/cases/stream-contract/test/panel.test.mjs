import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { createPanel } from "../panel.mjs";
import { encodeExport } from "../exports.mjs";
import { readScheduledExport } from "../scheduled-readers.mjs";

test("pausing holds current text until resume", () => {
  const panel = createPanel();
  const run = panel.start("east");
  panel.receive({ run, kind: "partial", text: "Local" });
  panel.pause();
  panel.receive({ run, kind: "partial", text: " replay" });
  assert.equal(panel.snapshot().draft, "Local");
  panel.resume();
  assert.equal(panel.snapshot().draft, "Local replay");
});

test("configured scheduled reader distinguishes pending from approved empty", () => {
  const job = JSON.parse(readFileSync(new URL("../fixtures/schedule.json", import.meta.url), "utf8"));
  const panel = createPanel();
  const run = panel.start("east");
  const read = () => readScheduledExport(job.reader, encodeExport(job.format, panel.snapshot()));
  assert.deepEqual(read(), { document_id: "east", summary: null, needs_review: true });
  panel.receive({ run, kind: "complete" });
  assert.equal(panel.approve(), true);
  assert.deepEqual(read(), { document_id: "east", summary: "", needs_review: false });
});
