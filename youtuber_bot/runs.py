"""Files for each experiment in runs/<concept_id>/."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from .schemas import Concept, FileEntry, Manifest

MANIFEST = "manifest.json"
CONCEPT = "concept.json"


class RunConflict(RuntimeError):
    """A run file exists with different content."""


def _write_once(path: Path, data: bytes) -> None:
    """Write a complete file, or keep an equal file that exists."""
    if path.exists():
        if path.read_bytes() != data:
            raise RunConflict(f"{path} exists with different content")
        return
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def write_run(runs_dir: Path, concept: Concept) -> Manifest:
    run_dir = runs_dir / str(concept.concept_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    data = concept.canonical_json().encode()
    entry = FileEntry(path=CONCEPT, sha256=hashlib.sha256(data).hexdigest(), size=len(data))
    manifest = Manifest(concept=concept, files=(entry,))
    _write_once(run_dir / CONCEPT, data)
    _write_once(run_dir / MANIFEST, manifest.canonical_json().encode())
    return manifest


def verify_run(runs_dir: Path, manifest: Manifest) -> list[str]:
    """Compare the files with the stored manifest. Return all problems."""
    run_dir = runs_dir / str(manifest.concept.concept_id)
    expected = {entry.path: (entry.sha256, entry.size) for entry in manifest.files}
    data = manifest.canonical_json().encode()
    expected[MANIFEST] = (hashlib.sha256(data).hexdigest(), len(data))

    problems = []
    for name, (digest, size) in sorted(expected.items()):
        path = run_dir / name
        if path.is_symlink() or not path.is_file():
            problems.append(f"missing: {name}")
            continue
        content = path.read_bytes()
        if len(content) != size or hashlib.sha256(content).hexdigest() != digest:
            problems.append(f"changed: {name}")
    if run_dir.is_dir():
        for path in sorted(run_dir.rglob("*")):
            name = path.relative_to(run_dir).as_posix()
            if not path.is_dir() and name not in expected:
                problems.append(f"unexpected: {name}")
    return problems
