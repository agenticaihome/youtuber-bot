import sqlite3
from datetime import datetime, timezone

import pytest

from youtuber_bot.publisher import DryRunPublisher
from youtuber_bot.runs import RunConflict, verify_run, write_run
from youtuber_bot.schemas import FileEntry, Manifest, MetricRecord
from youtuber_bot.store import ExperimentConflict, Store, StoreError


def metric(concept_id):
    return MetricRecord(
        concept_id=concept_id,
        platform="x",
        window_hours=24,
        impressions=100,
        ctr=0.1,
        retention=0.5,
        watch_time_sec=20.0,
        collected_at=datetime.now(timezone.utc),
    )


def test_records_survive_reopen(tmp_path, manifest):
    path = tmp_path / "a.db"
    concept_id = manifest.concept.concept_id
    records = DryRunPublisher().publish(manifest)
    with Store(path, create=True) as store:
        assert store.add_experiment(manifest) is True
        assert store.add_experiment(manifest) is False
        store.add_publications(records)
        store.add_metric(metric(concept_id))
    with Store(path) as store:
        assert store.get_experiment(concept_id) == manifest
        assert store.publications(concept_id) == records
        assert len(store.metrics(concept_id)) == 1


def test_same_id_with_different_content_fails(store, manifest):
    store.add_experiment(manifest)
    other = Manifest(
        concept=manifest.concept, files=(FileEntry(path="other", sha256="0" * 64, size=1),)
    )
    with pytest.raises(ExperimentConflict):
        store.add_experiment(other)
    assert store.get_experiment(manifest.concept.concept_id) == manifest


@pytest.mark.parametrize("table", ["experiments", "publications", "metrics"])
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE {0} SET concept_id = concept_id",
        "DELETE FROM {0}",
        "INSERT OR REPLACE INTO {0} SELECT * FROM {0}",
    ],
)
def test_database_rejects_changes(tmp_path, manifest, table, statement):
    path = tmp_path / "a.db"
    with Store(path, create=True) as store:
        store.add_experiment(manifest)
        store.add_publications(DryRunPublisher().publish(manifest))
        store.add_metric(metric(manifest.concept.concept_id))
    # A separate connection shows that the database applies the rule.
    db = sqlite3.connect(path)
    before = db.execute(f"SELECT * FROM {table}").fetchall()
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        db.execute(statement.format(table))
    assert before and db.execute(f"SELECT * FROM {table}").fetchall() == before
    db.close()


def test_records_need_an_experiment(store, manifest):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        store.add_metric(metric(manifest.concept.concept_id))


def test_unknown_schema_version_fails(tmp_path):
    path = tmp_path / "a.db"
    db = sqlite3.connect(path)
    db.execute("PRAGMA user_version = 99")
    db.close()
    for create in (True, False):
        with pytest.raises(StoreError, match="99"):
            Store(path, create=create)


def test_verify_finds_file_problems(tmp_path, manifest):
    runs = tmp_path / "runs"
    run_dir = runs / str(manifest.concept.concept_id)
    assert verify_run(runs, manifest) == []

    for name in ("concept.json", "manifest.json"):
        original = (run_dir / name).read_bytes()
        (run_dir / name).write_bytes(original.replace(b'"es"', b'"en"', 1))
        assert verify_run(runs, manifest) == [f"changed: {name}"]
        (run_dir / name).unlink()
        assert verify_run(runs, manifest) == [f"missing: {name}"]
        (run_dir / name).write_bytes(original)

    (run_dir / "extra").touch()
    assert verify_run(runs, manifest) == ["unexpected: extra"]


def test_write_run_does_not_replace_changed_files(tmp_path, manifest):
    runs = tmp_path / "runs"
    path = runs / str(manifest.concept.concept_id) / "concept.json"
    assert write_run(runs, manifest.concept) == manifest
    path.write_text("changed")
    with pytest.raises(RunConflict):
        write_run(runs, manifest.concept)
    assert path.read_text() == "changed"


def test_failed_write_leaves_no_partial_file(tmp_path, manifest, monkeypatch):
    def fail(*_):
        raise OSError("disk error")

    monkeypatch.setattr("youtuber_bot.runs.os.replace", fail)
    with pytest.raises(OSError, match="disk error"):
        write_run(tmp_path / "new", manifest.concept)
    assert [p for p in (tmp_path / "new").rglob("*") if p.is_file()] == []
