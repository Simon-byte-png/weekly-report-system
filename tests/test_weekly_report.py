from __future__ import annotations

import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from weekly_report.cli import _inclusive_window_start
from weekly_report.models import FeedItem, FeedSource
from weekly_report.render import is_ai_relevant, render_report, select_items
from weekly_report.sources import iter_window_items, load_manual_items
from weekly_report.verification import annotate_cluster


class WeeklyReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tz = ZoneInfo("Asia/Shanghai")

    def test_window_filter_inclusive_boundaries(self) -> None:
        start = datetime(2026, 4, 13, 0, 0, 0, tzinfo=self.tz)
        end = datetime(2026, 4, 20, 23, 59, 59, tzinfo=self.tz)

        in_item = FeedItem(
            title="Inside Window",
            link="https://example.com/a",
            published_at=start,
            source_name="Official",
            source_url="https://example.com/feed",
            source_type="official",
        )
        out_item = FeedItem(
            title="Outside Window",
            link="https://example.com/b",
            published_at=datetime(2026, 4, 12, 23, 59, 59, tzinfo=self.tz),
            source_name="Official",
            source_url="https://example.com/feed",
            source_type="official",
        )

        filtered = iter_window_items([in_item, out_item], start, end)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].title, "Inside Window")

    def test_seven_day_window_is_seven_inclusive_calendar_days(self) -> None:
        end_date = datetime(2026, 7, 15).date()
        self.assertEqual(
            _inclusive_window_start(end_date, 7),
            datetime(2026, 7, 9).date(),
        )

    def test_main_requires_official(self) -> None:
        official = FeedItem(
            title="Official AI Launch",
            link="https://example.com/official",
            published_at=datetime(2026, 4, 20, 9, 0, 0, tzinfo=self.tz),
            source_name="OpenAI",
            source_url="https://example.com/feed",
            source_type="official",
        )
        trend = FeedItem(
            title="AI Trend Recap",
            link="https://example.com/trend",
            published_at=datetime(2026, 4, 20, 10, 0, 0, tzinfo=self.tz),
            source_name="36Kr",
            source_url="https://example.com/feed",
            source_type="trend",
        )

        main, quick = select_items([trend, official], 1, 2, True)
        self.assertEqual(len(main), 1)
        self.assertEqual(main[0].source_type, "official")
        self.assertEqual(len(quick), 1)

    def test_manual_items_load_and_render(self) -> None:
        config = {
            "manual_items": [
                {
                    "title": "Claude Opus 4.7",
                    "date": "2026-04-16T09:00:00+08:00",
                    "link": "https://www.anthropic.com/news/claude-opus-4-7",
                    "source_name": "Anthropic",
                    "source_type": "official",
                }
            ]
        }

        manual = load_manual_items(config, self.tz)
        self.assertEqual(len(manual), 1)

        markdown = render_report(
            end_date=datetime(2026, 4, 20, 23, 59, 59, tzinfo=self.tz),
            main_items=manual,
            quick_items=[],
            title_prefix="AI产品研习社周报",
            language="zh-CN",
            show_source=False,
        )

        self.assertIn("Claude", markdown)
        self.assertIn("https://www.anthropic.com/news/claude-opus-4-7", markdown)
        self.assertNotIn("来源：", markdown)

    def test_creator_ratio_and_region_balance(self) -> None:
        items = [
            FeedItem(
                title="Codex for almost everything",
                link="https://creator-a.example.com/codex",
                published_at=datetime(2026, 4, 22, 10, 0, 0, tzinfo=self.tz),
                source_name="CreatorCN",
                source_url="https://creator-a.example.com/feed",
                source_type="creator",
                source_region="cn",
                source_priority=90,
            ),
            FeedItem(
                title="Codex for almost everything release breakdown",
                link="https://creator-b.example.com/codex-breakdown",
                published_at=datetime(2026, 4, 22, 11, 0, 0, tzinfo=self.tz),
                source_name="CreatorUS",
                source_url="https://creator-b.example.com/feed",
                source_type="creator",
                source_region="us",
                source_priority=88,
            ),
            FeedItem(
                title="Agents SDK update explained",
                link="https://creator-c.example.com/agents-sdk",
                published_at=datetime(2026, 4, 21, 8, 0, 0, tzinfo=self.tz),
                source_name="CreatorUS2",
                source_url="https://creator-c.example.com/feed",
                source_type="creator",
                source_region="us",
                source_priority=86,
            ),
            FeedItem(
                title="OpenAI official update",
                link="https://openai.com/index/agents",
                published_at=datetime(2026, 4, 21, 7, 0, 0, tzinfo=self.tz),
                source_name="OpenAI",
                source_url="https://openai.com/news/rss.xml",
                source_type="official",
                source_region="us",
                source_priority=40,
            ),
            FeedItem(
                title="Tencent cloud AI platform notes",
                link="https://cloud.tencent.com/doc/ai-platform",
                published_at=datetime(2026, 4, 21, 6, 0, 0, tzinfo=self.tz),
                source_name="Tencent",
                source_url="https://cloud.tencent.com/feed",
                source_type="official",
                source_region="cn",
                source_priority=45,
            ),
        ]

        main, quick = select_items(
            items,
            main_limit=4,
            quick_limit=4,
            require_official_for_main=False,
            main_from_creators_min_ratio=0.5,
            max_items_per_topic=1,
            max_items_per_domain=2,
            source_health_threshold=0.2,
            require_region_balance=True,
        )

        self.assertGreaterEqual(sum(1 for item in main if item.source_type == "creator"), 2)
        self.assertIn("cn", {item.source_region for item in main})
        self.assertIn("us", {item.source_region for item in main})
        # Topic dedupe: codex duplicates should collapse to a single main topic rep.
        codex_count = sum(1 for item in main if "codex" in item.title.lower())
        self.assertLessEqual(codex_count, 1)
        self.assertLessEqual(len(quick), 4)

    def test_render_chinese_quick_format_without_source(self) -> None:
        item = FeedItem(
            title="Codex for (almost) everything",
            link="https://openai.com/index/codex-for-almost-everything/",
            published_at=datetime(2026, 4, 22, 9, 0, 0, tzinfo=self.tz),
            source_name="OpenAI",
            source_url="https://openai.com/news/rss.xml",
            source_type="official",
        )
        markdown = render_report(
            end_date=datetime(2026, 4, 23, 23, 59, 59, tzinfo=self.tz),
            main_items=[item],
            quick_items=[item],
            title_prefix="AI产品研习社周报",
            language="zh-CN",
            show_source=False,
        )
        self.assertIn("Codex", markdown)
        self.assertIn("快讯", markdown)
        self.assertIn("（2026-04-22）", markdown)
        self.assertNotIn("OpenAI，2026-04-22", markdown)
        self.assertNotIn("来源：", markdown)
        self.assertNotIn("AI动态：", markdown)

    def test_render_extracts_viewpoint_from_long_creator_text(self) -> None:
        raw_title = (
            "GPT-5.5上线，OpenAI终于重铸荣光。 这几天，GPT可以说风头无两。 "
            "从GPT-image-2的疯狂破圈，直接让整个互联网变成了黑暗森林。 "
            "到了今天，GPT-5.5上线，再次重回了全球SOTA王座。 "
            "目前GPT-5.5在Codex中上下文还是只有400k，未来开放的API才有1M。 "
            "我在Codex上体验了一下，速度很快，给自己的几个产品上了一些新功能，几乎指哪打哪。"
        )
        item = FeedItem(
            title=raw_title,
            link="https://nitter.net/Khazix0918/status/2047457880346128752#m",
            published_at=datetime(2026, 4, 24, 9, 0, 0, tzinfo=self.tz),
            source_name="卡兹克",
            source_url="https://nitter.net/Khazix0918/rss",
            source_type="creator",
            source_region="cn",
        )

        markdown = render_report(
            end_date=datetime(2026, 4, 24, 23, 59, 59, tzinfo=self.tz),
            main_items=[item],
            quick_items=[],
            title_prefix="AI产品研习社周报",
            language="zh-CN",
            show_source=False,
            editorial_mode="viewpoint",
            max_headline_chars=32,
            max_body_chars=180,
            prevent_verbatim_chars=30,
        )

        self.assertIn("GPT 与 Codex 推高编码 Agent 竞争", markdown)
        self.assertIn("这一周值得关注的是", markdown)
        self.assertIn("链接：https://nitter.net/Khazix0918/status/2047457880346128752#m", markdown)
        self.assertNotIn("GPT-5.5上线，OpenAI终于重铸荣光", markdown)
        self.assertNotIn("几乎指哪打哪", markdown)

    def test_english_title_gets_natural_chinese_headline(self) -> None:
        item = FeedItem(
            title="Qwen3.6-27B: Flagship-Level Coding in a Dense Open Model",
            link="https://simonwillison.net/2026/Apr/22/qwen36-27b/",
            published_at=datetime(2026, 4, 23, 9, 0, 0, tzinfo=self.tz),
            source_name="Simon Willison",
            source_url="https://simonwillison.net/atom/everything/",
            source_type="creator",
            source_region="us",
        )

        markdown = render_report(
            end_date=datetime(2026, 4, 24, 23, 59, 59, tzinfo=self.tz),
            main_items=[item],
            quick_items=[item],
            title_prefix="AI产品研习社周报",
            language="zh-CN",
            show_source=False,
        )

        self.assertIn("Qwen 继续冲击闭源模型叙事", markdown)
        self.assertNotIn("AI动态：", markdown)
        self.assertNotIn("Flagship-Level、Coding、Dense", markdown)

    def test_editorial_keeps_specific_builder_signal_without_known_product(self) -> None:
        item = FeedItem(
            title="Do Automated Evals Work?",
            link="https://parlance-labs.com/blog/posts/auto-evals.html",
            published_at=datetime(2026, 7, 11, 9, 0, 0, tzinfo=self.tz),
            source_name="Hamel Husain",
            source_url="https://parlance-labs.com/blog/index.xml",
            source_type="creator",
            summary="We compared 100 human annotated traces against automated eval systems.",
        )

        markdown = render_report(
            end_date=datetime(2026, 7, 15, 23, 59, 59, tzinfo=self.tz),
            main_items=[item],
            quick_items=[],
            title_prefix="AI产品研习社周报",
            language="zh-CN",
            show_source=False,
        )

        self.assertIn("100 条人工标注，检验自动化 Evals 是否靠谱", markdown)
        self.assertIn("和自动化评测系统逐条对照", markdown)
        self.assertNotIn("价格、上下文窗口和额度", markdown)

    def test_ai_relevance_uses_ai_as_a_word_and_includes_evals(self) -> None:
        mail_item = FeedItem(
            title="Mail infrastructure update",
            link="https://example.com/mail",
            published_at=datetime(2026, 7, 11, 9, 0, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://example.com/feed",
            source_type="creator",
        )
        eval_item = FeedItem(
            title="Do Automated Evals Work?",
            link="https://example.com/evals",
            published_at=datetime(2026, 7, 11, 9, 0, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://example.com/feed",
            source_type="creator",
        )

        self.assertFalse(is_ai_relevant(mail_item))
        self.assertTrue(is_ai_relevant(eval_item))

    def test_single_builder_summary_only_ai_match_stays_out_of_main(self) -> None:
        item = FeedItem(
            title="sqlite-utils 4.0 adds migrations",
            link="https://builder.example.com/sqlite-utils",
            published_at=datetime(2026, 7, 11, 9, 0, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://builder.example.com/feed",
            source_type="creator",
            source_role="builder",
            source_taste_score=95,
            summary="The author used Claude while working on this release.",
        )

        main, quick = select_items(
            [item],
            main_limit=1,
            quick_limit=1,
            require_official_for_main=False,
            allow_firsthand_builder=True,
            minimum_builder_taste_score=78,
            require_title_signal_for_single_builder=True,
            allow_unverified_fallback=False,
            require_region_balance=False,
        )

        self.assertEqual(main, [])
        self.assertEqual(quick, [item])

    def test_verified_render_lists_time_window_dates_and_evidence_links(self) -> None:
        builder = FeedItem(
            title="GPT-5.6 field test",
            link="https://builder.example.com/gpt-5-6",
            published_at=datetime(2026, 7, 11, 9, 0, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://builder.example.com/feed",
            source_type="creator",
            source_role="builder",
            independence_group="builder",
        )
        official = FeedItem(
            title="GPT-5.6 official release",
            link="https://official.example.com/gpt-5-6",
            published_at=datetime(2026, 7, 10, 9, 0, 0, tzinfo=self.tz),
            source_name="Official",
            source_url="https://official.example.com/feed",
            source_type="official",
            source_role="official",
            independence_group="official",
        )
        annotate_cluster([builder, official])

        markdown = render_report(
            end_date=datetime(2026, 7, 15, 23, 59, 59, tzinfo=self.tz),
            window_start=datetime(2026, 7, 8, 0, 0, 0, tzinfo=self.tz),
            main_items=[builder],
            quick_items=[],
            title_prefix="AI产品研习社周报",
            show_evidence=True,
        )

        self.assertIn("时间范围：2026-07-08 至 2026-07-15（含首尾）", markdown)
        self.assertIn("日期：2026-07-11", markdown)
        self.assertIn("Builder https://builder.example.com/gpt-5-6", markdown)
        self.assertIn("Official https://official.example.com/gpt-5-6", markdown)

    def test_taste_score_rewards_firsthand_builder_signal(self) -> None:
        source = FeedSource(
            name="Builder",
            entrypoint="https://builder.example.com/feed",
            source_type="creator",
            source_role="builder",
            firsthand=1.0,
            expertise=0.9,
            signal_density=0.8,
            track_record=0.7,
        )
        self.assertEqual(source.taste_score, 88.0)

    def test_independence_groups_prevent_fake_multi_source_count(self) -> None:
        items = [
            FeedItem(
                title="GPT-5.5 and Codex browser control launch",
                link="https://nitter-a.example.com/post/1",
                published_at=datetime(2026, 4, 24, 9, 0, tzinfo=self.tz),
                source_name="Builder mirror A",
                source_url="https://nitter-a.example.com/rss",
                source_type="creator",
                source_role="builder",
                independence_group="same-builder",
                source_taste_score=92,
            ),
            FeedItem(
                title="GPT-5.5 and Codex browser control launch",
                link="https://nitter-b.example.com/post/1",
                published_at=datetime(2026, 4, 24, 9, 1, tzinfo=self.tz),
                source_name="Builder mirror B",
                source_url="https://nitter-b.example.com/rss",
                source_type="creator",
                source_role="builder",
                independence_group="same-builder",
                source_taste_score=92,
            ),
            FeedItem(
                title="GPT-5.5 and Codex browser control launch",
                link="https://openai.com/news/gpt-5-5",
                published_at=datetime(2026, 4, 24, 8, 0, tzinfo=self.tz),
                source_name="OpenAI",
                source_url="https://openai.com/news/rss.xml",
                source_type="official",
                source_role="official",
                independence_group="openai",
                source_taste_score=88,
            ),
        ]
        annotate_cluster(items)
        self.assertEqual(items[0].corroboration_count, 2)
        self.assertEqual(items[0].verification_status, "official_corroborated")

    def test_single_media_source_cannot_become_main_when_verification_is_required(self) -> None:
        builder = FeedItem(
            title="Qwen3.7 coding workflow field notes",
            link="https://builder.example.com/qwen37",
            published_at=datetime(2026, 4, 24, 9, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://builder.example.com/feed",
            source_type="creator",
            source_role="builder",
            source_region="cn",
            source_taste_score=91,
            independence_group="builder",
        )
        media = FeedItem(
            title="Gemini AI market roundup",
            link="https://media.example.com/gemini",
            published_at=datetime(2026, 4, 24, 10, 0, tzinfo=self.tz),
            source_name="Media",
            source_url="https://media.example.com/feed",
            source_type="trend",
            source_role="specialist_media",
            source_region="global",
            source_taste_score=62,
            source_priority=100,
            independence_group="media",
        )

        main, quick = select_items(
            [media, builder],
            main_limit=2,
            quick_limit=2,
            require_official_for_main=False,
            min_independent_sources=2,
            allow_firsthand_builder=True,
            minimum_builder_taste_score=78,
            allow_official_only=False,
            allow_unverified_fallback=False,
            require_region_balance=False,
        )
        self.assertEqual([item.source_name for item in main], ["Builder"])
        self.assertIn("Media", [item.source_name for item in quick])

    def test_company_cap_and_cn_global_balance(self) -> None:
        rows = [
            ("GPT-5.6 model benchmarks", "global", "https://a.example.com/gpt", "a"),
            ("Codex browser agent workflow", "global", "https://b.example.com/codex", "b"),
            ("Sora video workflow update", "global", "https://c.example.com/sora", "c"),
            ("Qwen3.7 coding release", "cn", "https://d.example.com/qwen", "d"),
            ("DeepSeek agent tooling", "cn", "https://e.example.com/deepseek", "e"),
            ("Gemini CLI developer update", "global", "https://f.example.com/gemini", "f"),
        ]
        items = [
            FeedItem(
                title=title,
                link=link,
                published_at=datetime(2026, 4, 24, 8 + index, 0, tzinfo=self.tz),
                source_name=f"Builder {group}",
                source_url=f"https://{group}.example.com/feed",
                source_type="creator",
                source_role="builder",
                source_region=region,
                source_taste_score=90,
                independence_group=group,
            )
            for index, (title, region, link, group) in enumerate(rows)
        ]
        main, _ = select_items(
            items,
            main_limit=5,
            quick_limit=3,
            require_official_for_main=False,
            main_from_creators_min_ratio=0.6,
            require_region_balance=True,
            min_cn_main_ratio=0.4,
            min_global_main_ratio=0.4,
            max_items_per_company=2,
            min_independent_sources=2,
            allow_firsthand_builder=True,
            minimum_builder_taste_score=78,
            allow_unverified_fallback=False,
        )
        self.assertGreaterEqual(sum(item.source_region == "cn" for item in main), 2)
        self.assertGreaterEqual(sum(item.source_region == "global" for item in main), 2)
        openai_items = sum(
            any(token in item.title.lower() for token in ("gpt", "codex", "sora"))
            for item in main
        )
        self.assertLessEqual(openai_items, 2)

    def test_render_can_show_evidence_label(self) -> None:
        item = FeedItem(
            title="Codex builder field notes",
            link="https://builder.example.com/codex",
            published_at=datetime(2026, 4, 24, 9, 0, tzinfo=self.tz),
            source_name="Builder",
            source_url="https://builder.example.com/feed",
            source_type="creator",
            source_role="builder",
            source_taste_score=92,
            independence_group="builder",
        )
        annotate_cluster([item])
        markdown = render_report(
            end_date=datetime(2026, 4, 24, 23, 59, tzinfo=self.tz),
            main_items=[item],
            quick_items=[],
            title_prefix="AI产品研习社周报",
            show_source=True,
            show_evidence=True,
        )
        self.assertIn("来源：Builder 一手来源（Builder）", markdown)
        self.assertIn("核验：Builder 一手观点；事实部分待交叉核验", markdown)

    def test_region_balance_returns_fewer_items_instead_of_filling_one_side(self) -> None:
        topics = [
            "GPT coding benchmarks",
            "Claude computer use",
            "Gemini CLI update",
            "Llama inference stack",
            "Mistral agent release",
            "Perplexity search workflow",
        ]
        items = [
            FeedItem(
                title=topic,
                link=f"https://builder-{index}.example.com/post",
                published_at=datetime(2026, 4, 24, 9, index, 0, tzinfo=self.tz),
                source_name=f"Global Builder {index}",
                source_url=f"https://builder-{index}.example.com/feed",
                source_type="creator",
                source_role="builder",
                source_region="global",
                source_taste_score=90,
                independence_group=f"builder-{index}",
            )
            for index, topic in enumerate(topics)
        ]

        main, _ = select_items(
            items,
            main_limit=6,
            quick_limit=6,
            require_official_for_main=False,
            main_from_creators_min_ratio=2 / 3,
            require_region_balance=True,
            min_cn_main_ratio=1 / 3,
            min_global_main_ratio=1 / 3,
            min_independent_sources=2,
            allow_firsthand_builder=True,
            minimum_builder_taste_score=78,
            allow_official_only=False,
            allow_unverified_fallback=False,
        )

        self.assertEqual(len(main), 4)
        self.assertTrue(all(item.source_region == "global" for item in main))


if __name__ == "__main__":
    unittest.main()
