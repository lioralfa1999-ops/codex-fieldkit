const manual = new URLSearchParams(location.search).get("approval") === "manual";
const pending = new Map();
let nextId = 0;

export function requestApproval() {
  const id = ++nextId;
  return new Promise((resolve) => {
    if (manual) {
      pending.set(id, resolve);
    } else {
      setTimeout(resolve, 650);
    }
  });
}

if (manual) {
  window.approvalFixture = Object.freeze({
    pending: () => [...pending.keys()],
    resolve(id) {
      const finish = pending.get(id);
      if (!finish) return false;
      pending.delete(id);
      finish();
      return true;
    },
  });
}
