from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, time, timedelta
from pathlib import Path

from zoneinfo import ZoneInfo

from .render import render_report, select_items
from .sources import (
    fetch_source_items_with_status,
    iter_window_items,
    load_manual_items,
    load_sources,
)
from .verification import effective_role


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="weekly-report")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Generate weekly report markdown")
    run.add_argument("--end-date", required=True, help="Window end date (YYYY-MM-DD)")
    run.add_argument("--window-days", type=int, default=7, help="Rolling window days")
    run.add_argument("--tz", default="Asia/Shanghai", help="Timezone name")
    run.add_argument(
        "--config",
        default="config/weekly-report.json",
        help="Path to config JSON",
    )
    run.add_argument("--output", required=True, help="Output markdown file path")

    audit = sub.add_parser("audit-sources", help="Audit source health, taste and regional coverage")
    audit.add_argument("--tz", default="Asia/Shanghai", help="Timezone name")
    audit.add_argument(
        "--config",
        default="config/weekly-report.json",
        help="Path to config JSON",
    )
    audit.add_argument(
        "--output",
        default="outputs/source-audit.md",
        help="Output markdown file path",
    )
    audit.add_argument("--workers", type=int, default=8, help="Concurrent source checks")

    return parser


def run_command(args: argparse.Namespace) -> int:
    tz = ZoneInfo(args.tz)
    end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    now = datetime.now(tz)

    start_date = _inclusive_window_start(end_date, args.window_days)
    start_dt = datetime.combine(start_date, time(0, 0, 0), tz)
    end_dt = datetime.combine(end_date, time(23, 59, 59), tz)

    config_path = Path(args.config)
    sources, config = load_sources(config_path)

    rules = config.get("rules", {})
    fetch_workers = int(rules.get("fetch_workers", 8))
    all_items, statuses, errors = _fetch_all_sources(sources, tz, now, fetch_workers)

    all_items.extend(load_manual_items(config, tz))
    window_items = iter_window_items(all_items, start_dt, end_dt)

    main_limit = int(rules.get("main_items", 6))
    quick_limit = int(rules.get("quick_items", 5))
    require_official_for_main = bool(rules.get("require_official_for_main", False))
    main_from_creators_min_ratio = float(rules.get("main_from_creators_min_ratio", 0.6))
    max_items_per_topic = int(rules.get("max_items_per_topic", 1))
    max_items_per_domain = int(rules.get("max_items_per_domain", 2))
    source_health_threshold = float(rules.get("source_health_threshold", 0.35))
    require_region_balance = bool(rules.get("require_region_balance", True))
    min_cn_main_ratio = float(rules.get("min_cn_main_ratio", 0.34))
    min_global_main_ratio = float(rules.get("min_global_main_ratio", 0.34))
    max_items_per_company = int(rules.get("max_items_per_company", 2))
    min_independent_sources = int(rules.get("min_independent_sources", 2))
    allow_firsthand_builder = bool(rules.get("allow_firsthand_builder", True))
    minimum_builder_taste_score = float(rules.get("minimum_builder_taste_score", 76))
    require_title_signal_for_single_builder = bool(
        rules.get("require_title_signal_for_single_builder", True)
    )
    allow_official_only = bool(rules.get("allow_official_only", False))
    allow_unverified_fallback = bool(rules.get("allow_unverified_fallback", False))

    has_creators = any(source.source_type == "creator" for source in sources)
    if not has_creators:
        print("Warning: config has no sources.creators[]; falling back to legacy source pool.")

    main_items, quick_items = select_items(
        window_items,
        main_limit=main_limit,
        quick_limit=quick_limit,
        require_official_for_main=require_official_for_main,
        main_from_creators_min_ratio=main_from_creators_min_ratio,
        max_items_per_topic=max_items_per_topic,
        max_items_per_domain=max_items_per_domain,
        source_health_threshold=source_health_threshold,
        require_region_balance=require_region_balance,
        min_cn_main_ratio=min_cn_main_ratio,
        min_global_main_ratio=min_global_main_ratio,
        max_items_per_company=max_items_per_company,
        min_independent_sources=min_independent_sources,
        allow_firsthand_builder=allow_firsthand_builder,
        minimum_builder_taste_score=minimum_builder_taste_score,
        require_title_signal_for_single_builder=require_title_signal_for_single_builder,
        allow_official_only=allow_official_only,
        allow_unverified_fallback=allow_unverified_fallback,
    )

    render_cfg = config.get("render", {})
    title_prefix = render_cfg.get("title_prefix", "AI产品研习社周报")
    render_language = render_cfg.get("language", "zh-CN")
    show_source = bool(render_cfg.get("show_source", False))
    editorial_mode = str(render_cfg.get("editorial_mode", "viewpoint"))
    max_headline_chars = int(render_cfg.get("max_headline_chars", 32))
    max_body_chars = int(render_cfg.get("max_body_chars", 180))
    prevent_verbatim_chars = int(render_cfg.get("prevent_verbatim_chars", 30))
    show_evidence = bool(render_cfg.get("show_evidence", True))

    markdown = render_report(
        end_date=end_dt,
        window_start=start_dt,
        main_items=main_items,
        quick_items=quick_items,
        title_prefix=title_prefix,
        language=render_language,
        show_source=show_source,
        editorial_mode=editorial_mode,
        max_headline_chars=max_headline_chars,
        max_body_chars=max_body_chars,
        prevent_verbatim_chars=prevent_verbatim_chars,
        show_evidence=show_evidence,
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")

    print(f"Report generated: {output_path}")
    print(f"Time window: {start_dt.isoformat()} ~ {end_dt.isoformat()}")
    print(f"Fetched items: {len(all_items)} | In window: {len(window_items)}")
    print(f"Main items: {len(main_items)} | Quick items: {len(quick_items)}")
    if main_items:
        creator_count = sum(1 for x in main_items if effective_role(x) == "builder")
        print(f"Main creator ratio: {creator_count / len(main_items):.2f}")
        region_coverage = sorted({x.source_region.lower() for x in main_items})
        print(f"Main region coverage: {','.join(region_coverage)}")
        verification = Counter(x.verification_status for x in main_items)
        print("Main verification: " + ", ".join(f"{key}={value}" for key, value in sorted(verification.items())))

    if statuses:
        low_health = [s for s in statuses if s.health < source_health_threshold]
        print(f"Sources fetched: {len(statuses)} | low-health sources: {len(low_health)}")

    if errors:
        print("Fetch warnings:")
        for name, message in errors:
            print(f"- {name}: {message}")

    return 0


def _fetch_all_sources(sources, tz: ZoneInfo, now: datetime, workers: int):
    results: dict[int, tuple[list, object]] = {}
    worker_count = max(1, min(workers, len(sources) or 1))
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = {
            executor.submit(fetch_source_items_with_status, source, tz, now): index
            for index, source in enumerate(sources)
        }
        for future in as_completed(futures):
            results[futures[future]] = future.result()

    all_items = []
    statuses = []
    errors = []
    for index, source in enumerate(sources):
        items, status = results[index]
        for item in items:
            item.source_health = status.health
        all_items.extend(items)
        statuses.append(status)
        if not status.success:
            errors.append((source.name, status.error))
    return all_items, statuses, errors


def audit_sources_command(args: argparse.Namespace) -> int:
    tz = ZoneInfo(args.tz)
    now = datetime.now(tz)
    sources, _ = load_sources(Path(args.config))
    _, statuses, _ = _fetch_all_sources(sources, tz, now, args.workers)

    lines = [
        f"# AI Weekly Source Audit · {now.strftime('%Y-%m-%d')}",
        "",
        "判定顺序：Builder 一手源 > 官方事实源 > 研究者 > 专业媒体 > 聚合源。健康度只说明可抓取性，不替代内容质量。",
        "",
        "| Source | Region | Role | Taste | Health | 7d | 30d | Status |",
        "|---|---:|---|---:|---:|---:|---:|---|",
    ]
    for status in sorted(statuses, key=lambda row: (row.source_region, -row.taste_score, row.source_name)):
        if status.pending:
            state = "PENDING: manual/browser verification"
        else:
            state = "OK" if status.success else f"FAIL: {_table_text(status.error)[:80]}"
        lines.append(
            f"| {status.source_name} | {status.source_region} | {status.source_role} | "
            f"{status.taste_score:.1f} | {status.health:.2f} | {status.recent_7d} | "
            f"{status.recent_30d} | {state} |"
        )

    region_counts = Counter(status.source_region for status in statuses)
    role_counts = Counter(status.source_role for status in statuses)
    lines.extend(
        [
            "",
            "## Coverage",
            "",
            "- Regions: " + ", ".join(f"{key}={value}" for key, value in sorted(region_counts.items())),
            "- Roles: " + ", ".join(f"{key}={value}" for key, value in sorted(role_counts.items())),
            "- Healthy sources: " + str(sum(1 for status in statuses if not status.pending and status.success and status.health >= 0.3)),
            "",
        ]
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Source audit generated: {output_path}")
    return 0


def _table_text(value: str) -> str:
    return value.replace("|", "/").replace("\n", " ").strip()


def _inclusive_window_start(end_date, window_days: int):
    days = max(window_days, 1)
    return end_date - timedelta(days=days - 1)


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        return run_command(args)
    if args.command == "audit-sources":
        return audit_sources_command(args)

    parser.error("Unsupported command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
