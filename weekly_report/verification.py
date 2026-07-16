from __future__ import annotations

from collections import OrderedDict
from urllib.parse import urlparse

from .models import FeedItem


PRIMARY_ROLES = {"builder", "official", "researcher"}
VERIFIED_STATUSES = {"official_corroborated", "builder_corroborated", "multi_source"}


def effective_role(item: FeedItem) -> str:
    if item.source_role:
        return item.source_role
    if item.source_type == "creator":
        return "builder"
    if item.source_type == "official":
        return "official"
    if item.source_type == "research":
        return "researcher"
    return "specialist_media"


def effective_taste_score(item: FeedItem) -> float:
    if item.source_taste_score != 50.0:
        return item.source_taste_score
    defaults = {
        "builder": 82.0,
        "official": 78.0,
        "researcher": 84.0,
        "specialist_media": 58.0,
        "aggregator": 35.0,
    }
    return defaults.get(effective_role(item), 50.0)


def annotate_cluster(items: list[FeedItem]) -> None:
    if not items:
        return

    unique_groups: OrderedDict[str, FeedItem] = OrderedDict()
    for item in sorted(items, key=effective_taste_score, reverse=True):
        group = _independence_group(item)
        unique_groups.setdefault(group, item)

    evidence = list(unique_groups.values())
    roles = {effective_role(item) for item in evidence}
    count = len(evidence)
    has_official = "official" in roles
    has_builder = "builder" in roles

    if has_official and count >= 2:
        status = "official_corroborated"
        verification_score = 100.0
    elif count >= 3:
        status = "multi_source"
        verification_score = 92.0
    elif has_builder and count >= 2:
        status = "builder_corroborated"
        verification_score = 84.0
    elif has_builder:
        status = "firsthand_builder"
        verification_score = 70.0
    elif has_official:
        status = "official_only"
        verification_score = 65.0
    else:
        status = "single_source"
        verification_score = 32.0

    evidence_names = [item.source_name for item in evidence]
    evidence_links = [item.link for item in evidence]
    for item in items:
        item.verification_status = status
        item.verification_score = verification_score
        item.corroboration_count = count
        item.evidence_sources = evidence_names
        item.evidence_links = evidence_links


def eligible_for_main(
    item: FeedItem,
    *,
    min_independent_sources: int,
    allow_firsthand_builder: bool,
    minimum_builder_taste_score: float,
    allow_official_only: bool,
) -> bool:
    if item.pinned:
        return True
    if item.corroboration_count >= max(min_independent_sources, 1):
        return True
    role = effective_role(item)
    if (
        allow_firsthand_builder
        and role == "builder"
        and effective_taste_score(item) >= minimum_builder_taste_score
    ):
        return True
    return allow_official_only and role == "official"


def verification_label(item: FeedItem) -> str:
    status = item.verification_status
    if status == "official_corroborated":
        return f"官方原文 + {max(item.corroboration_count - 1, 1)} 个独立信源"
    if status == "multi_source":
        return f"{item.corroboration_count} 个独立信源交叉验证"
    if status == "builder_corroborated":
        return f"Builder 一手信号 + {max(item.corroboration_count - 1, 1)} 个独立信源"
    if status == "firsthand_builder":
        return "Builder 一手观点；事实部分待交叉核验"
    if status == "official_only":
        return "官方一手发布；尚缺独立解读"
    return "单一信源；只进入观察池"


def _independence_group(item: FeedItem) -> str:
    if item.independence_group:
        return item.independence_group.lower()
    if item.source_id:
        return item.source_id.lower()
    domain = urlparse(item.link).netloc.lower()
    return domain or item.source_name.lower()
