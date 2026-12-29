from pathlib import Path

import pytest

from youtuber_bot.concept import create_concept, load_config
from youtuber_bot.runs import write_run
from youtuber_bot.store import Store

CONFIGS = Path(__file__).parent.parent / "config"
AMBIENT = CONFIGS / "ambient_medieval_fantasy.yaml"
EXPLANATORY = CONFIGS / "explanatory_home_electricity.yaml"
CONFIG = EXPLANATORY


@pytest.fixture
def config():
    return load_config(CONFIG)


@pytest.fixture
def manifest(config, tmp_path):
    return write_run(tmp_path / "runs", create_concept(config, 7))


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "test.db", create=True) as value:
        yield value
