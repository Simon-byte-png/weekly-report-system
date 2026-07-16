# Source Policy

## Contents

- Source roles
- Taste score
- Verification states
- Regional and company balance
- Source maintenance

## Source roles

| Role | Use | Main-item rule |
|---|---|---|
| `builder` | First-hand build notes, tests, workflows, launches with direct experience | May stand alone only as labelled viewpoint when taste score passes the threshold |
| `official` | Release facts, documentation, changelogs, model cards | Needs independent interpretation for a main factual claim unless policy explicitly allows official-only items |
| `researcher` | Technical analysis, evaluations, papers, measurement | Strong corroboration; may anchor analysis when evidence is original |
| `specialist_media` | Discovery, interviews, reported context | Cannot promote a factual claim alone |
| `aggregator` | Broad scanning and quick-news discovery | Observation pool only unless primary evidence is also present |

Do not classify a company blog as a Builder merely because engineers wrote it. Use `official` unless the item is a named person's first-hand account with an independent editorial identity.

## Taste score

Each source carries four values from 0 to 1:

| Dimension | Weight | Question |
|---|---:|---|
| `firsthand` | 35% | Did the source build, test, measure, or directly announce the thing? |
| `expertise` | 25% | Does the source have demonstrated domain depth? |
| `signal_density` | 25% | How often does a post contain actionable information instead of repetition? |
| `track_record` | 15% | Has the source stayed accurate and useful over time? |

The computed score is 0–100. A single Builder viewpoint needs at least the configured `minimum_builder_taste_score`; the default is 78.
When `require_title_signal_for_single_builder` is enabled, a single-source Builder item must name the AI/Agent/Evals signal in its title. A passing mention buried in the body is not enough for the main list.
Examples of explicit title signals include a named model or product, `AI`, `Agent`, `LLM`, `Evals`, `Token`, `MCP`, or an equivalent Chinese term. Borderline titles stay in the observation pool unless corroborated or pinned after manual review.

Do not increase taste merely because a source is famous, large, or posts often. Popularity is not a scoring dimension.

## Verification states

Independence is based on editorial/organizational identity, not URL count. Configure `independence_group` so mirrors and reposts collapse into one group.

| State | Meaning |
|---|---|
| `official_corroborated` | Official primary material plus at least one independent source |
| `multi_source` | At least three independent groups without an official anchor |
| `builder_corroborated` | Builder first-hand material plus at least one independent group |
| `firsthand_builder` | One high-taste Builder viewpoint; factual parts still need checking |
| `official_only` | Official release without independent interpretation |
| `single_source` | One non-primary source; observation pool only |

For an opinion, verify identity and direct provenance; do not pretend the opinion itself can be fact-checked. For a factual statement inside that opinion, look for an official source, documentation, a model card, a repository, a paper, or an independent measurement.

## Regional and company balance

- Treat `cn` as the China pool and every other region as the global pool.
- Apply balance after topic clustering so duplicate coverage cannot satisfy a region quota.
- Default main-list targets: at least one-third China and one-third global.
- “Enough candidates” means enough eligible, deduplicated topic clusters remain after verification, source-health, company, domain, and title-signal filters to meet a target. Otherwise return fewer items and report the shortfall.
- Limit a company to two main items. Map product families to their parent company, for example GPT/Codex/Sora to OpenAI and Claude/Opus/Sonnet to Anthropic.
- Do not force balance by promoting an unverified item. Return fewer main items when one pool lacks evidence.

## Source maintenance

Run `audit-sources` before a report or after changing configuration.

- `health` measures fetchability and recent activity; it does not measure truth or taste.
- Keep stable original RSS/Atom/sitemap endpoints when available.
- Mark sources without stable feeds as `pending` manual/browser sources.
- Keep media and aggregators for discovery even when active, but do not let activity volume overpower Builder taste.
- Remove or disable a source after repeated failures when no verified fallback exists.

For mixed Builder/Researcher identities, classify the item by the evidence it contributes: shipping notes, field tests, and direct measurements use `builder`; papers, benchmark methodology, and analysis without product ownership use `researcher`.
