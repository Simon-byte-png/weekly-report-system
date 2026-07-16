---
name: weekly-report-system
description: Generate and maintain a high-taste AI product weekly report from global and Chinese Builder, official, researcher, and specialist-media sources. Use when collecting AI signals, auditing source quality, cross-checking claims, balancing China and global coverage, selecting weekly stories, or preparing evidence-backed social-media digests.
---

# Weekly Report System

## Goal

Turn one week of AI noise into a short, source-backed product brief. Prefer people who build, test, research, and publish first-hand evidence. Do not optimize for volume or virality.

Read [references/source-policy.md](references/source-policy.md) before changing sources, scoring candidates, or judging whether an item is verified.

## Workflow

1. Audit the source pool before generating a report:

   ```bash
   ./weekly-report audit-sources \
     --config config/weekly-report.json \
     --output outputs/source-audit.md
   ```

2. Treat failed or stale sources as discovery gaps. Use a verified fallback, browser verification, or a manual item. Never invent a feed endpoint or pretend a failed source is healthy.

3. Generate the report:

   ```bash
   ./weekly-report run \
     --end-date YYYY-MM-DD \
     --window-days 7 \
     --tz Asia/Shanghai \
     --config config/weekly-report.json \
     --output outputs/weekly-report-YYYY-MM-DD.md
   ```

4. Inspect the main list against the quality gate below. If it fails, fix the source pool or evidence rather than lowering the rules.

## Quality gate

- Keep at least two-thirds of main items from high-taste Builders when enough candidates exist.
- Keep China and global coverage at or above one-third each when enough verified candidates exist.
- Allow no more than two of six main items about the same company.
- Treat mirrors, syndicated copies, and reposts as one independence group.
- Promote factual claims only when two independent groups support them.
- Allow a single high-taste Builder post only as a clearly labelled first-hand viewpoint.
- Require a single-source Builder main item to state the AI/Agent/Evals signal in its title; summary-only matches stay in the observation pool.
- Keep a lone media report in the observation/quick pool; do not use it as a main factual anchor.
- Preserve the original link, publication date, inclusive time window, and evidence label for every main item.
- For corroborated items, list every independent evidence source and its original link; a verification label alone is not auditable evidence.

## Editorial rules

- Lead with the product signal, not the press-release wording.
- Explain why the item changes a workflow, capability boundary, cost, distribution channel, or product choice.
- Distinguish fact, first-hand experience, analysis, and inference.
- Do not turn one person's opinion into consensus.
- Do not copy long passages. Paraphrase and retain the source link.
- Prefer six strong main items over filling the quota with weak material.

## Social-media mode

When preparing a social post, use this order:

1. One concrete hook about what changed this week.
2. Three to six signals with source and verification labels.
3. One China/global contrast when the evidence supports it.
4. One product judgement that is explicitly marked as analysis.
5. Original links or a link to the full weekly report.

Avoid claims such as “everyone is discussing” unless the independent-source count supports them.

## Failure policy

- Return fewer main items when evidence is insufficient.
- Mark pending manual/browser sources as pending.
- Report broken sources in the audit instead of silently replacing them with lower-quality aggregators.
- Keep official releases and independent commentary separate until they are clustered as the same event.
