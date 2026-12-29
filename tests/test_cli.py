import os
import socket
from pathlib import Path
from uuid import UUID

import pytest
from typer.testing import CliRunner

from conftest import CONFIG
from youtuber_bot.cli import app
from youtuber_bot.publisher import LivePublishingUnavailable, get_publisher
from youtuber_bot.store import Store


@pytest.fixture
def run(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("YOUTUBER_BOT_DB", str(tmp_path / "bot.db"))
    monkeypatch.setenv("YOUTUBER_BOT_RUNS", str(tmp_path / "runs"))
    yield lambda *args: CliRunner().invoke(app, [str(arg) for arg in args])
    assert list(work.iterdir()) == []  # No command uses the working directory.


@pytest.fixture
def concept_id(run):
    assert run("init").exit_code == 0
    result = run("create", "--config", CONFIG, "--seed", 7)
    assert result.exit_code == 0, result.output
    return result.output.strip()


def publications(concept_id):
    with Store(Path(os.environ["YOUTUBER_BOT_DB"])) as store:
        return store.publications(UUID(concept_id))


def test_full_dry_run_uses_no_network(run, concept_id, monkeypatch):
    def no_network(*_, **__):
        raise AssertionError("network use")

    monkeypatch.setattr(socket, "socket", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    assert concept_id in run("show", concept_id).output
    assert run("verify", concept_id).exit_code == 0
    result = run("publish", concept_id)
    assert result.exit_code == 0, result.output
    assert [r.platform for r in publications(concept_id)] == ["youtube", "x"]
    assert {r.mode for r in publications(concept_id)} == {"dry-run"}


def test_create_and_init_can_run_again(run, concept_id):
    assert run("init").exit_code == 0
    assert run("create", "--config", CONFIG, "--seed", 7).output.strip() == concept_id


def test_live_mode_fails(run, concept_id):
    with pytest.raises(LivePublishingUnavailable):
        get_publisher("live")
    result = run("publish", concept_id, "--mode", "live")
    assert result.exit_code == 1
    assert "live publishing is not available" in result.output
    assert publications(concept_id) == []


def test_changed_run_is_not_published(run, concept_id, tmp_path):
    (tmp_path / "runs" / concept_id / "concept.json").write_text("changed")
    assert run("verify", concept_id).exit_code == 1
    assert run("publish", concept_id).exit_code == 1
    assert publications(concept_id) == []


def test_errors_are_clear(run, tmp_path):
    missing_db = run("create", "--config", CONFIG, "--seed", 7)
    assert missing_db.exit_code == 1 and "init" in missing_db.output
    assert not (tmp_path / "bot.db").exists()
    run("init")
    assert "does not exist" in run("show", UUID(int=1)).output
    (tmp_path / "bad.yaml").write_text("niche: [")
    assert run("create", "--config", tmp_path / "bad.yaml", "--seed", 7).exit_code == 1


def test_path_options_replace_the_environment(run, tmp_path):
    other = ("--db", tmp_path / "other" / "a.db", "--runs", tmp_path / "other" / "runs")
    assert run("init", *other).exit_code == 0
    assert (tmp_path / "other" / "a.db").is_file() and (tmp_path / "other" / "runs").is_dir()
    assert not (tmp_path / "bot.db").exists() and not (tmp_path / "runs").exists()


@pytest.mark.parametrize("variable", ["YOUTUBER_BOT_DB", "YOUTUBER_BOT_RUNS"])
@pytest.mark.parametrize("value", [None, "", "relative/path", "~/path"])
def test_storage_paths_must_be_given_and_absolute(run, monkeypatch, tmp_path, variable, value):
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)
    assert run("init").exit_code == 2
    assert not (tmp_path / "bot.db").exists()
