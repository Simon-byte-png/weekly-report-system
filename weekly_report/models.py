from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class FeedSource:
    name: str
    entrypoint: str
    source_type: str  # creator / official / trend
    entry_type: str = "rss_atom"  # rss_atom / sitemap / manual_source
    category: str = ""
    region: str = "global"
    priority: int = 0
    enabled: bool = True
    pending: bool = False
    fallbacks: list[str] | None = None
    manual_items: list[dict[str, Any]] | None = None
    source_id: str = ""
    source_role: str = ""  # builder / official / researcher / specialist_media / aggregator
    independence_group: str = ""
    firsthand: float = 0.5
    expertise: float = 0.5
    signal_density: float = 0.5
    track_record: float = 0.5

    @property
    def url(self) -> str:
        # Backward-compatible alias for code paths still using `url`.
        return self.entrypoint

    @property
    def is_creator(self) -> bool:
        return self.source_type == "creator" or self.source_role == "builder"

    @property
    def taste_score(self) -> float:
        score = (
            0.35 * self.firsthand
            + 0.25 * self.expertise
            + 0.25 * self.signal_density
            + 0.15 * self.track_record
        )
        return round(max(0.0, min(score, 1.0)) * 100, 1)


@dataclass
class FeedItem:
    title: str
    link: str
    published_at: datetime
    source_name: str
    source_url: str
    source_type: str
    summary: str = ""
    pinned: bool = False
    source_region: str = "global"
    source_priority: int = 0
    source_health: float = 1.0
    source_id: str = ""
    cluster_id: str = ""
    source_role: str = ""
    independence_group: str = ""
    source_taste_score: float = 50.0
    verification_status: str = "single_source"
    verification_score: float = 0.0
    corroboration_count: int = 1
    evidence_sources: list[str] = field(default_factory=list)
    evidence_links: list[str] = field(default_factory=list)

    @property
    def date_label(self) -> str:
        return self.published_at.strftime("%Y-%m-%d")
