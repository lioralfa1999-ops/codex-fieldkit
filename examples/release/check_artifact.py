import json
from pathlib import Path

artifact = json.loads(Path(__file__).with_name("artifact.json").read_text(encoding="utf-8"))
assert artifact["version"] == "1.4.0"
assert artifact["features"]["report_download"] is True
print(f"Local artifact {artifact['build']} ({artifact['version']}) includes report_download")
