import { readFileSync } from "node:fs";
import { createPanel } from "./panel.mjs";
import { encodeExport } from "./exports.mjs";
import { readScheduledExport } from "./scheduled-readers.mjs";

const [mode, source, ...rest] = process.argv.slice(2);
if (mode !== "--offline" || !source || rest.length) {
  console.error("Usage: node offline-demo.mjs --offline <fixture.json>");
  process.exit(2);
}

const fixture = JSON.parse(readFileSync(source, "utf8"));
const job = JSON.parse(readFileSync(new URL("./fixtures/schedule.json", import.meta.url), "utf8"));
const panel = createPanel();
const runs = new Map();
const actions = new Map([
  ["start", (step) => runs.set(step.as, panel.start(step.document))],
  ["retry", (step) => runs.set(step.as, panel.retry())],
  ["pause", panel.pause],
  ["resume", panel.resume],
  ["cancel", panel.cancel],
  ["approve", panel.approve],
  ["receive", (step) => panel.receive({ ...step, run: runs.get(step.run) })],
]);

for (const step of fixture.steps) {
  const action = actions.get(step.action);
  if (!action) throw new Error(`Unknown replay action ${step.action}`);
  action(step);
}

const state = panel.snapshot();
const record = readScheduledExport(job.reader, encodeExport(job.format, state));
console.log(JSON.stringify({ panel: state, job: job.job, record }, null, 2));
