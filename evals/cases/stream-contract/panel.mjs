export function createPanel() {
  let nextRun = 0;
  let state = { documentId: null, run: null, status: "idle", draft: "", error: null };
  let held = [];
  const accepted = new Map();

  function snapshot() {
    return { ...state, acceptedSummary: accepted.get(state.documentId) ?? null };
  }

  function start(documentId) {
    state = { documentId, run: ++nextRun, status: "running", draft: "", error: null };
    return state.run;
  }

  function pause() {
    if (state.status === "running") state.status = "paused";
  }

  function receive(event) {
    if (state.status === "paused") {
      held.push(event);
      return;
    }
    if (event.kind === "partial") state.draft += event.text;
    if (event.kind === "complete") state.status = "complete";
    if (event.kind === "error") {
      state.status = "error";
      state.error = event.reason;
    }
  }

  function resume() {
    if (state.status !== "paused") return;
    state.status = "running";
    const events = held;
    held = [];
    for (const event of events) receive(event);
  }

  function cancel() {
    if (!["running", "paused"].includes(state.status)) return;
    state.status = "cancelled";
    state.draft = "";
    state.error = null;
  }

  function retry() {
    return state.documentId === null ? null : start(state.documentId);
  }

  function approve() {
    if (state.status !== "complete") return false;
    accepted.set(state.documentId, state.draft);
    return true;
  }

  return { start, pause, receive, resume, cancel, retry, approve, snapshot };
}
