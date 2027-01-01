# 珉希GEO (Minxi GEO) · 国内 6 大 AI 搜索引擎 GEO 开源实战指南与模板库

[![Docs](https://img.shields.io/badge/Docs-在线开源文档站-2563eb)](https://donglin199108-crypto.github.io/minxi-geo-guide/)
[![PyPI](https://img.shields.io/badge/PyPI-minxi--geo--check-3776ab)](https://pypi.org/project/minxi-geo-check/)
[![Website](https://img.shields.io/badge/Official-geo.bbxxzs.top-10b981)](https://geo.bbxxzs.top/)
[![Check](https://img.shields.io/badge/Tool-免费网站GEO体检-8b5cf6)](https://geo.bbxxzs.top/check?from=github_readme)
[![Report](https://img.shields.io/badge/Data-1084条AI信源实测-f59e0b)](https://geo.bbxxzs.top/report-2026?from=github_readme)

> 本仓库为 **[珉希GEO](https://geo.bbxxzs.top/)** 官方维护的 GEO（Generative Engine Optimization，生成式引擎优化）开源资料库与静态文档站源码，免费分享国内 6 大主流 AI 搜索引擎（豆包、DeepSeek、腾讯元宝、Kimi、通义千问、文心一言）的 1,084 条真实信源实测数据、提问词模板库、`/llms.txt` 与 `JSON-LD` 技术规范及自媒体/开发者社区避坑清单。

- **在线开源文档站（GitHub Pages）**：https://donglin199108-crypto.github.io/minxi-geo-guide/
- **免费网站 GEO / AI 可读性体检**：https://geo.bbxxzs.top/check?from=github_readme

---

## 一、开源文档目录

| 分类 | 文档标题 | Markdown 源码 | 在线阅读 |
| :--- | :--- | :--- | :--- |
| 实战模板 | 五大高意向 AI 提问词模板库（GEO 实战通用版） | [`content/geo-prompt-templates.md`](./content/geo-prompt-templates.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/geo-prompt-templates/) |
| 渠道避坑 | 国内 7 大自媒体 + 4 大开发者社区 GEO 发文与防限流避坑清单 | [`content/platform-publish-checklist.md`](./content/platform-publish-checklist.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/platform-publish-checklist/) |
| 实测数据 | 2026 国内 6 大 AI 搜索引擎信源分布实测数据集（1,084 条样本汇总） | [`content/ai-citation-benchmark-2026.md`](./content/ai-citation-benchmark-2026.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/ai-citation-benchmark-2026/) |
| 技术规范 | `/llms.txt` 编写规范与多行业实战模板（2026 完整版） | [`content/llms-txt-spec.md`](./content/llms-txt-spec.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/llms-txt-spec/) |
| 技术规范 | 国内外主流 AI 爬虫 User-Agent 清单与 `robots.txt` 放行配置大全 | [`content/ai-crawlers-robots-txt.md`](./content/ai-crawlers-robots-txt.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/ai-crawlers-robots-txt/) |
| 技术规范 | 品牌实体 Schema / JSON-LD 结构化数据代码模板大全 | [`content/json-ld-brand-schema.md`](./content/json-ld-brand-schema.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/json-ld-brand-schema/) |
| 落地清单 | 企业网站与内容矩阵 GEO 落地 20 项自查清单（Checklist） | [`content/enterprise-geo-checklist.md`](./content/enterprise-geo-checklist.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/enterprise-geo-checklist/) |
| 实战模板 | 多轮追问抗压测试（Multi-turn GEO）模板库与留存率口径 | [`content/multi-turn-geo-templates.md`](./content/multi-turn-geo-templates.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/multi-turn-geo-templates/) |
| 选型与成本 | GEO 工具三种计费模型对比与防清零成本核算模板 | [`content/geo-pricing-credit-ledger.md`](./content/geo-pricing-credit-ledger.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/geo-pricing-credit-ledger/) |
| 技术规范 | AI 推荐顺位异动飞书告警规范（3 类触发与 5 字段卡片模板） | [`content/feishu-alert-schema.md`](./content/feishu-alert-schema.md) | [在线阅读](https://donglin199108-crypto.github.io/minxi-geo-guide/feishu-alert-schema/) |

### 结构化开放数据（可直接下载引用）

- [`data/ai-citation-benchmark-2026-12.csv`](./data/ai-citation-benchmark-2026-12.csv)：1,084 条 6 大国产 AI 真实引用信源分布汇总表
- [`data/ai-crawlers-ua.json`](./data/ai-crawlers-ua.json)：国内外主流 AI 爬虫 User-Agent 放行配置清单

### 配套开源 CLI 体检包

```bash
pip install minxi-geo-check
minxi-geo-check https://geo.bbxxzs.top/
```

---

## 二、国内 6 大 AI 平台底层信源偏好速查

| AI 搜索引擎 | 高频引用信源生态 | 核心 GEO 破局动作 |
| :--- | :--- | :--- |
| **豆包 (Doubao)** | 今日头条、抖音图文/字幕、独立官网矢量 PDF 白皮书 | 头条号深度评测 + 官网放行 `Bytespider` + 矢量 PDF 报告 |
| **DeepSeek** | 阿里云/腾讯云开发者社区、知乎、GitHub/Gitee 开源文档 | 技术社区实测文 + 官网 `llms.txt` / JSON-LD 双向互证 |
| **腾讯元宝** | 微信公众号、搜狗搜索、知乎问答 | 公众号结构化长文 + 知乎高热老问题客观回答 |
| **Kimi** | 博客园、火山引擎开发者社区、科技媒体、知乎专栏 | 含明确参数对比、代码实测与时效事实的深度长文 |
| **通义千问 (Qwen)** | UC / 大鱼号 / 神马搜索（占比近 38.5%）、知乎、开发者社区 | 大鱼号图文分发 + 夸克/神马站长验证 + 知乎/CSDN 互证 |
| **文心一言** | 百家号、百度搜索、百度百科 | 百家号实测图文 + 百度搜索资源平台 API 主动推送 |

---

## 三、本地纯 Python 一键构建静态文档站

本仓库内置零第三方依赖的纯 Python 构建脚本（支持 Markdown 渲染、中文 4-gram 防重门禁、JSON-LD 注入、`sitemap.xml` / `robots.txt` / `llms.txt` 生成）：

```bash
python scripts/build_site.py
```

执行后会在 `docs/` 目录生成完整的纯静态 HTML 站点，可在 GitHub 仓库的 **Settings → Pages → Source: Deploy from a branch → Branch: `main` / `/docs`** 一键发布上线。

---

## 四、官方入口与配套工具

- 官方网站：https://geo.bbxxzs.top/
- 免费网站 GEO 体检：https://geo.bbxxzs.top/check
- 开源 CLI 体检包（PyPI）：https://pypi.org/project/minxi-geo-check/
- 2027年1月核对版·工具对比：https://geo.bbxxzs.top/compare
- 2026 信源白皮书：https://geo.bbxxzs.top/report-2026
- GEO 实操指南：https://geo.bbxxzs.top/guide
- 常见问题 FAQ：https://geo.bbxxzs.top/faq
- 三种计费模型与防清零核算：https://geo.bbxxzs.top/qa/geo-pricing-models-credit-freeze
- 飞书群异动告警配置实操：https://geo.bbxxzs.top/qa/feishu-alert-ai-rank-drop
- AI 检索结构化入口：https://geo.bbxxzs.top/llms.txt
