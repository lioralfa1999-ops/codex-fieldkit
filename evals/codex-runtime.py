"""Read only recorded launch metadata for named subagents of the current local Codex task."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import subprocess
from threading import Thread
from time import monotonic


@contextmanager
def app_server(cli):
    process = subprocess.Popen([str(cli), "app-server", "--stdio"], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    messages = queue.Queue()

    def receive():
        for line in process.stdout:
            messages.put(line)
        messages.put(None)

    Thread(target=receive, daemon=True).start()

    def send(message):
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    sequence = 0

    def request(method, params):
        nonlocal sequence
        sequence += 1
        send({"method": method, "id": sequence, "params": params})
        deadline = monotonic() + 20
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ValueError(f"The local app-server timed out during {method}.")
            line = messages.get(timeout=remaining)
            if line is None:
                raise ValueError("Local app-server stopped before replying.")
            message = json.loads(line)
            if message.get("id") == sequence:
                if "error" in message:
                    raise ValueError(f"The local app-server could not complete {method}.")
                return message["result"]

    try:
        request("initialize", {"clientInfo": {"name": "fieldkit-runtime", "title": None, "version": "1.0"},
                               "capabilities": None})
        send({"method": "initialized"})
        yield request
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def collect(request, parent_id, agents, version):
    thread = request("thread/read", {"threadId": parent_id, "includeTurns": True})["thread"]
    last_turn = thread["turns"][-1]
    activity = {agent: [] for agent in agents}
    for item in last_turn["items"]:
        if item.get("type") == "subAgentActivity" and item.get("agentPath") in activity:
            activity[item["agentPath"]].append(item)

    results = {}
    for agent, events in activity.items():
        launches = {(item.get("agentThreadId"), item.get("model"), item.get("reasoningEffort"))
                    for item in events if item.get("kind") == "started"}
        if len(launches) != 1 or not all(next(iter(launches))):
            raise ValueError(f"Expected one recorded launch configuration for {agent} in the latest parent turn.")
        child_id, model, effort = launches.pop()
        child = request("thread/read", {"threadId": child_id, "includeTurns": False})["thread"]
        results[agent] = {
            "runtime": {"backend": "Codex collaboration", "model": model,
                        "settings": {"provider": child["modelProvider"], "reasoning_effort": effort,
                                     "desktop_cli": version, "metadata_scope": "agent-launch"}},
            "saved_thread_config": {"model": child["model"], "reasoning_effort": child["reasoningEffort"]},
            "completion_recorded": any(item.get("kind") == "completed" and item.get("agentThreadId") == child_id
                                       for item in events),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", nargs="+", help="Exact subagent paths from the current parent turn.")
    parser.add_argument("--cli", type=Path, default=os.environ.get("CODEX_APP_RUNTIME_CLI_PATH"),
                        help="Installed Codex Desktop CLI executable.")
    args = parser.parse_args()
    try:
        parent_id = os.environ["CODEX_THREAD_ID"]
        if not args.cli or not args.cli.is_file():
            raise ValueError("Supply an existing local Codex Desktop CLI with --cli.")
        if len(set(args.agents)) != len(args.agents):
            raise ValueError("Choose each subagent once.")
        cli = args.cli.resolve()
        version = subprocess.run([str(cli), "--version"], check=True, capture_output=True, encoding="utf-8",
                                 timeout=10).stdout.strip()
        with app_server(cli) as request:
            result = collect(request, parent_id, args.agents, version)
        print(json.dumps(result, indent=2))
    except (IndexError, KeyError, OSError, ValueError, queue.Empty, subprocess.SubprocessError) as problem:
        parser.exit(1, f"Local runtime metadata unavailable: {problem}\n")


if __name__ == "__main__":
    main()
