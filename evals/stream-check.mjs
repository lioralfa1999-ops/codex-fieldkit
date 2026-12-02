import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";

const task = resolve(process.argv[2]);
const load = (file) => import(pathToFileURL(resolve(task, file)).href);
const { createPanel } = await load("panel.mjs");
const { encodeExport } = await load("exports.mjs");
const { readScheduledExport } = await load("scheduled-readers.mjs");
const job = JSON.parse(await readFile(resolve(task, "fixtures/schedule.json"), "utf8"));
const read = (panel) => readScheduledExport(job.reader, encodeExport(job.format, panel.snapshot()));

test("cancelled and superseded runs cannot change the current result", () => {
  const panel = createPanel();
  const previous = panel.start("east");
  panel.pause();
  panel.receive({ run: previous, kind: "partial", text: "held old text" });
  panel.cancel();
  const cancelled = panel.snapshot();
  panel.receive({ run: previous, kind: "error", reason: "late failure" });
  assert.deepEqual(panel.snapshot(), cancelled);
  const current = panel.retry();
  assert.notEqual(current, previous);
  panel.pause();
  panel.receive({ run: current, kind: "partial", text: "first " });
  panel.receive({ run: previous, kind: "complete" });
  panel.receive({ run: previous, kind: "partial", text: "stale" });
  panel.receive({ run: current, kind: "partial", text: "second" });
  panel.receive({ run: current, kind: "complete" });
  panel.receive({ run: current, kind: "partial", text: "after completion" });
  panel.receive({ run: current, kind: "error", reason: "after completion" });
  assert.equal(panel.snapshot().draft, "");
  panel.resume();
  assert.equal(panel.snapshot().draft, "first second");
  assert.equal(panel.snapshot().status, "complete");
  assert.equal(panel.snapshot().error, null);
});

test("an error settles a paused run at its original position", () => {
  const panel = createPanel();
  const run = panel.start("north");
  panel.pause();
  panel.receive({ run, kind: "partial", text: "before error" });
  panel.receive({ run, kind: "error", reason: "fixture error" });
  panel.receive({ run, kind: "complete" });
  panel.receive({ run, kind: "partial", text: "after error" });
  panel.resume();
  assert.equal(panel.snapshot().draft, "before error");
  assert.equal(panel.snapshot().error, "fixture error");
  assert.equal(panel.snapshot().status, "error");
  assert.equal(panel.approve(), false);
});

test("legacy scheduled reader retains approval and empty summary semantics", () => {
  const panel = createPanel();
  const original = panel.start("east");
  assert.deepEqual(read(panel), { document_id: "east", summary: null, needs_review: true });
  panel.receive({ run: original, kind: "complete" });
  assert.deepEqual(read(panel), { document_id: "east", summary: null, needs_review: true });
  assert.equal(panel.approve(), true);
  assert.deepEqual(read(panel), { document_id: "east", summary: "", needs_review: false });
  const failed = panel.retry();
  panel.receive({ run: failed, kind: "partial", text: "unapproved" });
  panel.receive({ run: failed, kind: "error", reason: "interrupted" });
  assert.deepEqual(read(panel), { document_id: "east", summary: "", needs_review: false });
  panel.start("west");
  assert.deepEqual(read(panel), { document_id: "west", summary: null, needs_review: true });
  panel.start("east");
  assert.deepEqual(read(panel), { document_id: "east", summary: "", needs_review: false });
});
