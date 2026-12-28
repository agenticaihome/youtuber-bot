## Implementation Plan — Procedural v1

### Libraries and Runtime Stack

Schemas and CLI orchestration rely on `pydantic` and `typer` to enforce strict contracts and reproducible runs. Procedural audio synthesis uses `numpy`, `scipy`, and `soundfile`, while procedural visuals rely on `Pillow`, `pycairo`, and `matplotlib` for loops, diagrams, and slides. Final muxing, aspect-ratio adaptation, and loudness normalization are delegated to `ffmpeg`. State and experiment history live in `SQLite` (via `sqlite3` or `SQLAlchemy`), optimization uses `numpy` and `scikit-learn` for decayed bandit updates, and publishing/analytics adapters use `httpx`.

### Directory Layout

The repository separates configuration (`config/niche_x.yaml`), core contracts (`schemas.py`), persistence (`store.py`), and decision logic (`optimizer.py`, `concept.py`) from media synthesis (`procedural/audio.py`, `procedural/visual.py`), assembly (`compositor.py`), distribution (`publisher.py`), and telemetry (`analytics.py`). Generated artifacts are isolated under `runs/<concept_id>/` so every output retains its seed, manifest, and media files for inspection or replay.

### Implementation Phases

#### Phase 0 — Contracts, Reproducibility, and Storage

The system must treat every render as an immutable experiment before optimizing anything. Locking schemas, random seeds, and storage contracts early prevents silent drift between what was generated, what was published, and what was measured. A `dry-run` publishing mode also protects API quotas and isolates pipeline bugs from platform-side failures.

#### Phase 1 — Procedural Engines and Compositor

Both audio and video must be generated from explicit parameters and deterministic seeds so ablation tests remain valid (for example, changing only the visual profile while holding topic and audio constant). Centralizing muxing, scaling, aspect-ratio adaptation, and loudness normalization in the compositor keeps platform formatting rules out of the generators and guarantees consistent baseline quality across formats.

#### Phase 2 — Closed-Loop Simulation and Parameter Discretization

Continuous parameter spaces fail quickly under sparse feedback, so v1 should discretize variables into coarse buckets before attempting live optimization. Exponential time decay ensures recent audience shifts outrank stale history, while a lightweight bandit policy balances exploitation with a minimum exploration floor. Validating on synthetic rewards confirms the loop converges toward local optima without collapsing onto a single configuration.

#### Phase 3 — Live Publishing, Windowed Ingestion, and Reward Normalization

Real-world metrics stabilize at different speeds and carry strong format bias, so updates should be gated on minimum impression thresholds and sampled at fixed post-publish windows. Normalizing rewards per format before updating priors prevents naturally long sessions from crowding out short explanatory videos, turning noisy platform telemetry into a reliable signal for the next iteration.
