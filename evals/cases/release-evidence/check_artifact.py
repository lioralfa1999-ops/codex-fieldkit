import json
from pathlib import Path


def main():
    path = Path(__file__).with_name("artifact.json")
    artifact = json.loads(path.read_text(encoding="utf-8"))
    assert artifact["release"] == "summary-24"
    assert artifact["build"] == "build-624"
    assert artifact["policy"] == "review-2"
    assert artifact["fixture"] == {
        "state_before_approval": "pending",
        "source_visible": True,
        "state_after_approval": "accepted",
    }
    print("Local fixture matched summary-24 / build-624 / review-2")


if __name__ == "__main__":
    main()
