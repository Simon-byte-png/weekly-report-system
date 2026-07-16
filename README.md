<div align="center">

# Weekly Report System

### 不是更多 AI 信息，而是更好的信息源。

一个有 **taste** 的 AI 产品周报 Skill：优先跟踪真正做产品、写代码、做研究的人，覆盖国内与海外，并把每条结论的证据等级说清楚。

</div>

> 真正稀缺的不是信息，而是判断：该听谁、该相信到什么程度，以及什么时候宁可少发一条。

| 信源池 | 角色模型 | 区域覆盖 | 核验方式 |
|:---:|:---:|:---:|:---:|
| **31 个信源** | **5 类角色** | **🇨🇳 11 / 🌍 20** | **按独立主体计数** |

## 它和普通 AI 周报有什么不同？

| 普通聚合 | Weekly Report System |
|---|---|
| 谁更新得多，谁占版面 | **Builder 一手信号优先** |
| 同一新闻转载 10 次，像有 10 个证据 | 镜像、转载、同公司渠道只算 **1 个独立主体** |
| 只盯一家大公司或海外热点 | 国内、海外独立建池，主条各保留至少 **1/3** |
| 媒体标题直接变成事实 | 媒体只负责发现线索，结论回到原文、实测或研究 |
| 不够精彩也要凑满 | **证据不够就少发，不拿弱信号填坑** |

## Taste 不是感觉，是一套规则

每个信源都会得到一个 `Taste Score`：

| 维度 | 权重 | 判断问题 |
|---|---:|---|
| **一手程度** | 35% | 他真的做了、测了、发布了这件事吗？ |
| **专业深度** | 25% | 他是否长期在这个领域解决真实问题？ |
| **信号密度** | 25% | 内容里有多少可执行信息，而不是复读热点？ |
| **历史记录** | 15% | 过去的判断是否持续准确、值得信任？ |

主条还有几条硬约束：

- Builder 内容不少于主条的 **2/3**；单一 Builder 观点必须明确标注。
- 国内与海外各不少于 **1/3**；一边没有合格信号时，宁可少选。
- 同一家公司最多 **2 条**，避免周报变成某家公司的更新日志。
- 事实结论需要至少 **2 个独立主体**；转载和镜像不能冒充多方验证。
- 单一媒体报道只能进入观察池，不能独立成为主条。

## 一次真实运行

`2026-07-16`，覆盖最近 7 个自然日：

```text
31 个国内外信源
        ↓
184 条候选信息
        ↓
6 条主条 · 8 条快讯

Builder 占比 83%
国内与海外均有覆盖
2 条完成独立信源交叉核验
4 条明确标注为 Builder 一手观点
```

这次跑出来的信号包括：

- **宝玉**实测“原始人式提示词”：宣传口径节省 65% Token，实际只有 8.5%。
- **Hamel Husain**用 100 条人工标注的 Agent 轨迹，检验自动化 Evals 是否可靠。
- **Simon Willison**跟进 GPT-5.6，并与独立信源聚类核验。

## 信源角色

| Role | 代表来源 | 在系统里的作用 |
|---|---|---|
| `builder` | 宝玉、歸藏、Simon Willison、Hamel Husain、Chip Huyen | 一手构建、实测、工作流和复盘 |
| `official` | Qwen、DeepSeek、OpenAI、Anthropic、Google DeepMind | 发布事实、文档、模型卡和更新日志 |
| `researcher` | Interconnects、Sebastian Raschka、Lilian Weng | 评测、研究和技术分析 |
| `specialist_media` | 晚点、InfoQ、Latent Space、Understanding AI | 发现线索、采访和背景信息 |
| `aggregator` | IT之家、Ben's Bites | 扩大扫描范围，只进入观察池 |

## 工作流

```mermaid
flowchart LR
    A[31 个国内外信源] --> B[抓取与健康审计]
    B --> C[事件聚类与去重]
    C --> D[Taste Score 排序]
    D --> E[独立信源核验]
    E --> F[国内外平衡与公司限额]
    F --> G[Markdown 周报]
```

系统会为每条主条输出：

- 原始链接和发布日期；
- 来源角色与作者；
- `Builder 一手观点`、`官方原文 + 独立信源` 等核验标签；
- 已完成交叉核验时，列出全部独立证据源及其原链接。

## 快速开始

项目只使用 Python 标准库，不需要安装第三方包。

```bash
# 先检查 31 个信源能否抓取、最近是否更新
./weekly-report audit-sources \
  --config config/weekly-report.json \
  --output outputs/source-audit.md

# 生成最近 7 个自然日的周报
./weekly-report run \
  --end-date 2026-07-16 \
  --window-days 7 \
  --tz Asia/Shanghai \
  --config config/weekly-report.json \
  --output outputs/weekly-report-2026-07-16.md
```

## 配置

主配置位于 [`config/weekly-report.json`](config/weekly-report.json)：

- `sources.creators[]`：国内外 Builder 一手来源；
- `sources.official[]`：官方发布和事实锚点；
- `sources.research[]`：研究者、测评和技术分析；
- `sources.trend[]`：专业媒体和聚合器，只用于发现候选；
- `rules.*`：Builder 比例、多方核验、公司限额和国内外配比；
- `render.*`：输出语言、标题、正文长度和证据显示方式。

完整选人标准见 [`references/source-policy.md`](references/source-policy.md)，Skill 执行入口见 [`SKILL.md`](SKILL.md)。

## 测试

```bash
python3 -m unittest tests/test_weekly_report.py
```

## License

MIT
