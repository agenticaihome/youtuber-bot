"""Append-only SQLite storage."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from .schemas import SCHEMA_VERSION, Manifest, MetricRecord, PublishRecord

_TABLES = """
CREATE TABLE experiments (
    concept_id TEXT PRIMARY KEY NOT NULL,
    manifest_hash TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE publications (
    id INTEGER PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES experiments(concept_id),
    record_json TEXT NOT NULL
);
CREATE TABLE metrics (
    id INTEGER PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES experiments(concept_id),
    record_json TEXT NOT NULL
);
"""

# The insert trigger is necessary because INSERT OR REPLACE does not start
# delete triggers with the default SQLite settings.
_TRIGGERS = "".join(
    f"""
CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table}
BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END;
CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table}
BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END;
CREATE TRIGGER {table}_no_replace BEFORE INSERT ON {table}
WHEN EXISTS (SELECT 1 FROM {table} WHERE {key} = NEW.{key})
BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END;
"""
    for table, key in (("experiments", "concept_id"), ("publications", "id"), ("metrics", "id"))
)


class StoreError(RuntimeError):
    pass


class ExperimentConflict(StoreError):
    """The id exists with different content."""


class Store:
    def __init__(self, path: Path, *, create: bool = False) -> None:
        if not create and not path.is_file():
            raise StoreError(f"{path} does not exist. Run the init command first.")
        if create:
            path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            tables = self._db.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]
            if create and version == 0 and tables == 0:
                self._db.executescript(
                    f"BEGIN;{_TABLES}{_TRIGGERS}PRAGMA user_version = {SCHEMA_VERSION};COMMIT;"
                )
            elif version != SCHEMA_VERSION:
                raise StoreError(f"database schema is {version}, expected {SCHEMA_VERSION}")
        except BaseException:
            self._db.close()
            raise

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *_: object) -> None:
        self._db.close()

    def add_experiment(self, manifest: Manifest) -> bool:
        """Add an experiment. Return False if the same experiment exists."""
        concept_id = manifest.concept.concept_id
        existing = self.get_experiment(concept_id)
        if existing is not None:
            if existing != manifest:
                raise ExperimentConflict(f"experiment {concept_id} has different content")
            return False
        with self._db:
            self._db.execute(
                "INSERT INTO experiments VALUES (?, ?, ?, ?)",
                (
                    str(concept_id),
                    manifest.content_hash(),
                    manifest.canonical_json(),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return True

    def get_experiment(self, concept_id: UUID) -> Manifest | None:
        row = self._db.execute(
            "SELECT manifest_json, manifest_hash FROM experiments WHERE concept_id = ?",
            (str(concept_id),),
        ).fetchone()
        if row is None:
            return None
        manifest = Manifest.model_validate_json(row[0])
        if manifest.content_hash() != row[1]:
            raise StoreError(f"experiment {concept_id} does not agree with its hash")
        return manifest

    def add_publications(self, records: list[PublishRecord]) -> None:
        self._add("publications", records)

    def add_metric(self, record: MetricRecord) -> None:
        self._add("metrics", [record])

    def _add(self, table: str, records: list[PublishRecord] | list[MetricRecord]) -> None:
        with self._db:
            self._db.executemany(
                f"INSERT INTO {table} (concept_id, record_json) VALUES (?, ?)",
                [(str(record.concept_id), record.canonical_json()) for record in records],
            )

    def publications(self, concept_id: UUID) -> list[PublishRecord]:
        return [PublishRecord.model_validate_json(r) for r in self._records("publications", concept_id)]

    def metrics(self, concept_id: UUID) -> list[MetricRecord]:
        return [MetricRecord.model_validate_json(r) for r in self._records("metrics", concept_id)]

    def _records(self, table: str, concept_id: UUID) -> list[str]:
        rows = self._db.execute(
            f"SELECT record_json FROM {table} WHERE concept_id = ? ORDER BY id", (str(concept_id),)
        )
        return [row[0] for row in rows]
