import { requestApproval } from "./approval.mjs";

const STORAGE_KEY = "fieldkit-browser-flow-approved";
const source = {
  north: "נרשמה תצפית ליד השביל הצפוני.",
  south: "נרשמה תצפית ליד השער הדרומי.",
};
const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
const byId = (id) => document.getElementById(id);
const picker = byId("document");
const draft = byId("draft");
const opener = byId("open-review");
const dialog = byId("review-dialog");
const confirm = byId("confirm-approval");
const cancel = byId("cancel-review");
const status = byId("status");
const dialogStatus = byId("dialog-status");

function showSaved() {
  byId("saved-summary").textContent = saved[picker.value] ?? "אין תקציר מאושר";
}

function selectDocument() {
  draft.value = source[picker.value];
  status.textContent = "";
  showSaved();
}

function closeReview(message) {
  if (dialog.open) dialog.close();
  status.textContent = message;
  picker.focus();
}

function cancelReview() {
  closeReview("האישור בוטל.");
}

picker.addEventListener("change", selectDocument);
opener.addEventListener("click", () => {
  byId("preview").textContent = draft.value;
  status.textContent = "";
  dialogStatus.textContent = "";
  confirm.disabled = false;
  dialog.showModal();
});
cancel.addEventListener("click", cancelReview);
dialog.addEventListener("cancel", (event) => {
  event.preventDefault();
  cancelReview();
});

confirm.addEventListener("click", async () => {
  const documentId = picker.value;
  const summary = draft.value;
  confirm.disabled = true;
  dialogStatus.textContent = "ממתין לאישור…";
  cancel.focus();

  await requestApproval();
  saved[documentId] = summary;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
  showSaved();
  closeReview("התקציר אושר ונשמר.");
});

selectDocument();
