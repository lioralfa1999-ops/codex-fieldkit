"""Persist one local observation per planned trial without losing earlier rows."""

from collections.abc import Mapping
from contextlib import contextmanager
import errno
from io import StringIO
import os
from pathlib import Path
from stat import S_IMODE
from tempfile import NamedTemporaryFile
from time import monotonic, sleep

from compare import (OPTIONAL_OBSERVATION, REQUIRED_OBSERVATION, canonical, check_fields, read_json, require,
                     slot_key, validate_observation, validate_runtime)


if os.name == "nt":
    import msvcrt

    def try_lock(stream):
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl

    def try_lock(stream):
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def locked(path):
    # Keep a stable lock inode even when the log is replaced or temporarily absent.
    lock_path = path.with_name(path.name + ".lock")
    with lock_path.open("a+b") as lock:
        deadline = monotonic() + 5
        while True:
            lock.seek(0)
            try:
                try_lock(lock)
                break
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                if monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for observation log lock: {lock_path}") from error
                sleep(0.05)
        yield


def existing_rows(contents, plan):
    optional = OPTIONAL_OBSERVATION | ({"artifact_check"} if plan["schema_version"] == 2 else set())
    rows = {}
    slots = set()
    try:
        lines = StringIO(contents.decode("utf-8-sig"), newline=None)
    except UnicodeDecodeError as error:
        raise ValueError("Existing observation log is not valid UTF-8.") from error

    for number, line in enumerate(lines, 1):
        try:
            row = read_json(line)
            check_fields(row, "observation", REQUIRED_OBSERVATION, optional)
            trial_id = row["trial_id"]
            require(isinstance(trial_id, str), "trial_id must be a string")
            key = slot_key(row, plan)
            require(trial_id not in rows, "duplicate trial ID")
            require(key not in slots, "duplicate planned slot")
            require(trial_id in plan["trials"], "trial ID is outside this study")
            require(key == slot_key(plan["trials"][trial_id], plan), "trial ID belongs to a different planned slot")
            # Runtime drift is still evidence. Validate its shape without applying the planned-runtime gate.
            runtime = validate_runtime(row["runtime"]) if row["runtime"] is not None else None
            validate_observation(row, plan, runtime)
        except ValueError as error:
            raise ValueError(f"Existing observation log line {number}: {error}") from error
        rows[trial_id] = row
        slots.add(key)
    return rows


def replace_log(path, contents, line, mode):
    temporary = None
    try:
        with NamedTemporaryFile(mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp",
                                delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(contents)
            if contents not in (b"", b"\xef\xbb\xbf") and not contents.endswith((b"\n", b"\r")):
                stream.write(b"\n")
            stream.write(line)
            stream.flush()
            if mode is not None:
                os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def record_observation(path, plan, row, line):
    path = path.resolve()
    with locked(path):
        try:
            contents = path.read_bytes()
            mode = S_IMODE(path.stat().st_mode) if os.name != "nt" else None
        except FileNotFoundError:
            contents, mode = b"", None
        prior = existing_rows(contents, plan).get(row["trial_id"])
        if prior is not None:
            if canonical(prior) == canonical(row):
                return
            raise ValueError(f"Observation for trial {row['trial_id']} conflicts with the saved result.")
        replace_log(path, contents, (line + "\n").encode("utf-8"), mode)
