# Weekly Report System

English | [简体中文](./README_CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/Python-stdlib-blue.svg)](https://www.python.org/)

CLI / skill prototype that turns RSS, Atom, sitemap, and manual fact sources into a copy-ready Markdown weekly digest for AI news tracking.

## Quickstart

Python 3 standard library only (`requirements.txt` lists no third-party packages):

```bash
./weekly-report run \
  --end-date 2026-04-23 \
  --window-days 7 \
  --tz Asia/Shanghai \
  --config config/weekly-report.json \
  --output outputs/weekly-report-2026-04-23.md
```

## Features

- Source kinds: `rss_atom`, `sitemap`, `manual_source`
- Layered config for creator / official / trend feeds plus `manual_items`
- Time-window filter, clustering dedupe, topic/domain caps, source-health downranking
- Fixed Markdown shape: title, numbered lead items, briefs, visible links

## Configuration

Main file: `config/weekly-report.json`

- `sources.creators[]` / `sources.official[]` / `sources.trend[]`
- `manual_items[]`
- `rules.*` — selection, deduplication, source health, balance
- `render.*` — language, style, title, display options

## Layout

| Path | Role |
| --- | --- |
| `weekly-report` | Bash entry that runs `python3 -m weekly_report.cli` |
| `weekly_report/` | Fetch, editorial rules, render |
| `config/weekly-report.json` | Sources and rules |
| `tests/test_weekly_report.py` | Unit tests |

## Tests

```bash
python3 -m unittest tests/test_weekly_report.py
```

## Notes

- Historical generated reports are intentionally excluded via `.gitignore`.
- This public checkout focuses on the local CLI path; schedule automation can be wired separately without committing generated Markdown.

## License

MIT. See [LICENSE](./LICENSE).
