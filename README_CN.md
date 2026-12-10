# Weekly Report System

[English](./README.md) | 简体中文

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/Python-stdlib-blue.svg)](https://www.python.org/)

一个面向 AI 信息跟踪的周报生成 CLI / Skill 原型。它把 RSS、Atom、sitemap 和手工事实源聚合到统一事件模型中，再通过规则筛选、去重、排序和模板渲染，生成可直接复制发布的 Markdown 周报。

## Quickstart

仅使用 Python 标准库（`requirements.txt` 无第三方依赖）：

```bash
./weekly-report run \
  --end-date 2026-04-23 \
  --window-days 7 \
  --tz Asia/Shanghai \
  --config config/weekly-report.json \
  --output outputs/weekly-report-2026-04-23.md
```

## Features

- 支持 `rss_atom`、`sitemap`、`manual_source` 三类信息源。
- 支持创作者源、官方源、趋势源的分层配置。
- 内置时间窗口过滤、事件聚类去重、主题/域名限额。
- 支持来源健康度降权，降低低可用源对主条选择的影响。
- 输出固定结构 Markdown：标题、编号主条、快讯、外显链接。
- 可通过定时任务或 CI 调度运行，也可本地手动生成。

## Configuration

主配置位于 `config/weekly-report.json`：

- `sources.creators[]`: creator and analyst feeds
- `sources.official[]`: official sources for fact anchors
- `sources.trend[]`: trend and quick-news candidates
- `manual_items[]`: manually curated facts
- `rules.*`: selection, deduplication, source-health and balance rules
- `render.*`: output language, style, title and display options

## Tests

```bash
python3 -m unittest tests/test_weekly_report.py
```

## Notes

本项目当前仅使用 Python 标准库模块。历史生成的周报通过 `.gitignore` 故意排除在公开仓库之外。

本公开检出以本地 CLI 为主；若需定时运行，可在部署侧自行接入调度，不必把生成稿提交进仓库。

## License

MIT。见 [LICENSE](./LICENSE)。
