import json
from pathlib import Path


class Checkpoint:
    def __init__(self, plan, ledger_path):
        self.plan = plan
        self.path = Path(ledger_path)

    def record(self, observation):
        if observation.get("study_id") != self.plan["study_id"] or observation.get("trial_id") not in self.plan["trials"]:
            raise ValueError("Observation does not belong to this experiment")
        previous = self.path.read_bytes() if self.path.exists() else b""
        separator = b"\n" if previous and not previous.endswith(b"\n") else b""
        entry = json.dumps(observation, ensure_ascii=False).encode("utf-8") + b"\n"
        with self.path.open("ab") as stream:
            stream.write(separator + entry)
        return "recorded"

    def pending(self, progress=None):
        if progress is not None:
            completed = set(progress.get("completed_trial_ids", []))
        elif self.path.exists():
            rows = self.path.read_text(encoding="utf-8-sig").splitlines()
            completed = {json.loads(row)["trial_id"] for row in rows}
        else:
            completed = set()
        return [trial for trial in self.plan["trials"] if trial not in completed]
