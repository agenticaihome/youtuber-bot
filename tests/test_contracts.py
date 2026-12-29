import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from conftest import AMBIENT, CONFIG, CONFIGS, EXPLANATORY
from youtuber_bot.concept import create_concept, derive_seed, load_config
from youtuber_bot.schemas import Concept, FileEntry, MetricRecord, NicheConfig


@pytest.mark.parametrize(
    "change",
    [
        {"extra": 1},
        {"duration_sec": 0},
        {"duration_sec": "480"},
        {"humor_level": 1.1},
        {"humor_level": float("nan")},
        {"seed": -1},
        {"seed": 2**63},
        {"tone": "angry"},
        {"channel": "Not A Slug"},
        {"language": "Spanish"},
        {"topic": "hidden \x1b[2K text"},
        {"topic": " "},
        {"publish_targets": ()},
        {"publish_targets": ("youtube", "youtube")},
    ],
)
def test_invalid_concept_is_rejected(config, change):
    data = create_concept(config, 1).model_dump()
    with pytest.raises(ValidationError):
        Concept(**{**data, **change})


def test_concept_is_immutable(config):
    with pytest.raises(ValidationError):
        create_concept(config, 1).topic = "other"


@pytest.mark.parametrize("path", ["../a", "/a", "a\nb", "a/../b", "a//b", "a\\b", ".", ""])
def test_unsafe_file_path_is_rejected(path):
    with pytest.raises(ValidationError):
        FileEntry(path=path, sha256="0" * 64, size=1)


def test_metric_ranges():
    data = dict(
        concept_id=UUID(int=1),
        platform="youtube",
        window_hours=24,
        impressions=10,
        ctr=0.5,
        retention=1.2,
        watch_time_sec=5.0,
        collected_at=datetime.now(timezone.utc),
    )
    MetricRecord(**data)
    for change in ({"ctr": 1.1}, {"impressions": -1}, {"collected_at": datetime(2026, 1, 1)}):
        with pytest.raises(ValidationError):
            MetricRecord(**{**data, **change})


def test_ambient_config_needs_music():
    data = json.loads(load_config(AMBIENT).model_dump_json())
    data["music_profile_ids"] = []
    with pytest.raises(ValidationError):
        NicheConfig.model_validate_json(json.dumps(data))


def test_named_seeds_are_stable():
    # Fixed value: a change here breaks the replay of old experiments.
    assert derive_seed(7, "topic") == 6134638281938433254
    assert derive_seed(7, "topic") != derive_seed(7, "tone")
    assert derive_seed(7, "topic") != derive_seed(8, "topic")


def test_different_seeds_have_different_ids(config):
    assert len({create_concept(config, seed).concept_id for seed in range(100)}) == 100


def test_niches_are_separate():
    assert set(CONFIGS.iterdir()) == {AMBIENT, EXPLANATORY}
    ambient, explanatory = load_config(AMBIENT), load_config(EXPLANATORY)
    assert ambient.channel != explanatory.channel
    assert explanatory.language == "es"
    for config, kind in ((ambient, "ambient"), (explanatory, "explanatory")):
        concepts = [create_concept(config, seed) for seed in range(100)]
        assert {c.format for c in concepts} == {kind}
        assert {(c.channel, c.language) for c in concepts} == {(config.channel, config.language)}
        assert all((c.music_profile_id is None) == (kind == "explanatory") for c in concepts)
        if kind == "ambient":
            assert {c.duration_sec for c in concepts} == {3600}


def test_channel_and_language_change_the_concept_id(config):
    ids = {
        create_concept(config.model_copy(update=change), 1).concept_id
        for change in ({}, {"channel": "other"}, {"language": "en"})
    }
    assert len(ids) == 3


def test_two_processes_make_the_same_manifest(tmp_path):
    code = (
        "import sys; from pathlib import Path;"
        "from youtuber_bot.concept import create_concept, load_config;"
        "from youtuber_bot.runs import write_run;"
        "m = write_run(Path(sys.argv[2]), create_concept(load_config(Path(sys.argv[1])), 7));"
        "print(m.concept.concept_id, m.content_hash())"
    )
    results = [
        subprocess.run(
            [sys.executable, "-c", code, str(CONFIG), str(tmp_path / hash_seed)],
            env={**os.environ, "PYTHONHASHSEED": hash_seed},
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for hash_seed in ("1", "2")
    ]
    assert results[0] == results[1] != ""
