"""Publisher contract. This version has only a dry-run publisher."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from .schemas import Manifest, PublishRecord


class LivePublishingUnavailable(RuntimeError):
    pass


class Publisher(Protocol):
    def publish(self, manifest: Manifest) -> list[PublishRecord]: ...


class DryRunPublisher:
    """Describe each publication. Do not contact a platform."""

    def publish(self, manifest: Manifest) -> list[PublishRecord]:
        now = datetime.now(timezone.utc)
        return [
            PublishRecord(
                concept_id=manifest.concept.concept_id,
                platform=platform,
                channel=manifest.concept.channel,
                mode="dry-run",
                manifest_hash=manifest.content_hash(),
                title=manifest.concept.topic,
                created_at=now,
            )
            for platform in manifest.concept.publish_targets
        ]


def get_publisher(mode: str) -> Publisher:
    if mode == "dry-run":
        return DryRunPublisher()
    if mode == "live":
        raise LivePublishingUnavailable("live publishing is not available in this version")
    raise ValueError(f"unknown publish mode: {mode}")
