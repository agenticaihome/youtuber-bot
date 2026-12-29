"""Command line interface."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID

import typer
import yaml

from .concept import create_concept, load_config
from .publisher import get_publisher
from .runs import verify_run, write_run
from .schemas import MAX_SEED, Manifest
from .store import Store, StoreError

app = typer.Typer(no_args_is_help=True, add_completion=False)



def _absolute(path: Path) -> Path:
    if not path.is_absolute():
        raise typer.BadParameter("use an absolute path")
    return path


# There are no default paths. A default would depend on the working directory
# and could put the data on a disk that does not survive the instance.
Db = Annotated[
    Path,
    typer.Option(
        "--db", envvar="YOUTUBER_BOT_DB", callback=_absolute, help="Absolute path of the database."
    ),
]
Runs = Annotated[
    Path,
    typer.Option(
        "--runs", envvar="YOUTUBER_BOT_RUNS", callback=_absolute, help="Absolute path of the runs."
    ),
]


@contextmanager
def _errors() -> Iterator[None]:
    try:
        yield
    except (RuntimeError, ValueError, OSError, TypeError, sqlite3.Error, yaml.YAMLError) as error:
        if isinstance(error, typer.Exit):
            raise
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(1) from error


def _load(store: Store, concept_id: UUID) -> Manifest:
    manifest = store.get_experiment(concept_id)
    if manifest is None:
        raise StoreError(f"experiment {concept_id} does not exist")
    return manifest


def _check(runs: Path, manifest: Manifest) -> None:
    problems = verify_run(runs, manifest)
    if problems:
        raise StoreError("verification failed: " + "; ".join(problems))


@app.command()
def init(db: Db, runs: Runs) -> None:
    """Create the database and the run directory."""
    with _errors():
        with Store(db, create=True):
            runs.mkdir(parents=True, exist_ok=True)
        typer.echo(f"ready: {db}")


@app.command()
def create(
    config: Annotated[Path, typer.Option("--config", help="Niche configuration.")],
    seed: Annotated[int, typer.Option("--seed", min=0, max=MAX_SEED)],
    db: Db,
    runs: Runs,
) -> None:
    """Create an experiment from a configuration and a seed."""
    with _errors(), Store(db) as store:
        manifest = write_run(runs, create_concept(load_config(config), seed))
        store.add_experiment(manifest)
        typer.echo(manifest.concept.concept_id)


@app.command()
def show(concept_id: UUID, db: Db) -> None:
    """Show the stored manifest."""
    with _errors(), Store(db) as store:
        typer.echo(_load(store, concept_id).model_dump_json(indent=2))


@app.command()
def verify(concept_id: UUID, db: Db, runs: Runs) -> None:
    """Find changed, missing, or unexpected run files."""
    with _errors(), Store(db) as store:
        manifest = _load(store, concept_id)
        _check(runs, manifest)
        typer.echo(f"ok: {manifest.content_hash()}")


@app.command()
def publish(
    concept_id: UUID,
    db: Db,
    runs: Runs,
    mode: Annotated[str, typer.Option("--mode", help="Only dry-run is available.")] = "dry-run",
) -> None:
    """Record a simulated publication."""
    with _errors():
        publisher = get_publisher(mode)
        with Store(db) as store:
            manifest = _load(store, concept_id)
            _check(runs, manifest)
            records = publisher.publish(manifest)
            store.add_publications(records)
        for record in records:
            typer.echo(record.model_dump_json())


if __name__ == "__main__":
    app()
