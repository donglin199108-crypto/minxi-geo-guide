---
slug: ai-crawlers-robots-txt
title: 国内外主流 AI 爬虫 User-Agent 清单与 robots.txt 放行配置大全
description: 完整汇总豆包 Bytespider、百度 Baiduspider、必应 Bingbot、搜狗、神马、GPTBot、OAI-SearchBot、ClaudeBot、PerplexityBot 等爬虫标识，提供 3 套可直接复制的 robots.txt 模板与 WAF 误拦排查方法。
category: 技术规范
order: 5
updated: 2026-12-08
keywords: AI爬虫User-Agent,robots.txt放行AI,Bytespider配置,GPTBot放行,Cloudflare误拦AI爬虫
tldr: 很多企业官网内容写得很好，却在 AI 搜索里完全“查无此人”，第一大隐形杀手就是 robots.txt 或 CDN/WAF 把 Bytespider、Bingbot 或 AI 搜索爬虫直接挡在了门外。本文给出完整爬虫对照表与 3 套可直接落地的配置方案。
---

## 一、国内外主流 AI 搜索与检索爬虫 User-Agent 对照表

在为独立站做 GEO 技术适配时，以下爬虫决定了你的页面能否被国内 6 大 AI 与海外主流 AI 正常抓取和引用：

| 爬虫标识 (`User-Agent`) | 所属平台 / 生态 | 影响的 AI 搜索引擎 | 策略建议 |
| :--- | :--- | :--- | :--- |
| `Bytespider` | 字节跳动 / 头条搜索 | 豆包（Doubao）、头条搜索 | **必须放行**（很多默认 WAF 规则会误封） |
| `Baiduspider` | 百度搜索 | 文心一言、百度 AI 搜索 | **必须放行** |
| `Bingbot` | 微软必应 | DeepSeek、Kimi、ChatGPT Search、Copilot | **必须放行**（国内多家 AI 联网检索高度依赖） |
| `Sogou web spider` | 搜狗搜索 | 腾讯元宝、微信搜索 | **必须放行** |
| `YisouSpider` | 阿里神马 / 夸克 | 通义千问（Qwen）、夸克 AI | **必须放行** |
| `OAI-SearchBot` | OpenAI 实时搜索 | ChatGPT Search | 强烈建议放行 |
| `GPTBot` | OpenAI 训练与抓取 | OpenAI 生态 | 希望提升品牌曝光建议放行 |
| `PerplexityBot` | Perplexity AI | Perplexity 实时检索 | 强烈建议放行 |
| `ClaudeBot` | Anthropic | Claude 搜索与引用 | 建议放行 |
| `Google-Extended` | Google Gemini | Gemini / AI Overviews | 建议放行 |

---

## 二、3 套可直接复制的 `robots.txt` 配置模板

### 方案 A：全面拥抱 GEO（推荐绝大多数品牌官网与开源文档站）

显式放行所有主流搜索引擎与 AI 检索爬虫，同时屏蔽后台登录页与接口路径，并在末尾声明 `Sitemap`：

```text
User-agent: *
Allow: /
Disallow: /admin/
Disallow: /api/private/

# 显式放行国内主流 AI 与搜索爬虫
User-agent: Bytespider
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: Bingbot
Allow: /

User-agent: Sogou web spider
Allow: /

User-agent: YisouSpider
Allow: /

# 显式放行海外主流 AI 检索爬虫
User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

Sitemap: https://your-domain.com/sitemap.xml
```

### 方案 B：只允许“实时搜索引用”，不允许“模型底层训练”

适合对版权敏感、但仍希望出现在 AI 搜索答案与参考链接里的媒体或知识付费站点：

```text
User-agent: *
Allow: /

# 放行实时联网搜索引用爬虫
User-agent: Bingbot
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

# 屏蔽纯模型训练爬虫
User-agent: GPTBot
Disallow: /

User-agent: CCBot
Disallow: /

Sitemap: https://your-domain.com/sitemap.xml
```

---

## 三、比 `robots.txt` 更隐蔽的 3 个拦截坑（WAF / CDN 排查）

很多时候 `robots.txt` 写的是 `Allow: /`，但服务器日志里永远看不到 AI 爬虫，通常是因为以下 3 个隐形障碍：

1. **Cloudflare「AI 爬虫屏蔽」开关默认开启**：检查 Cloudflare 后台 `Security → Bots` 中是否误开启了 `Block AI Scrapers and Crawlers`，若是公开引流官网请关闭它，否则 `Bytespider` / `GPTBot` 会直接收到 `HTTP 403`。
2. **国内云服务器 / 宝塔 WAF 误把 `Bytespider` 当恶意扫描拦截**：许多防火墙默认规则会把高频抓取的字节爬虫拉黑。建议用命令行模拟 `User-Agent` 实测返回码：

```bash
curl -I -A "Mozilla/5.0 (compatible; Bytespider)" https://your-domain.com/
curl -I -A "Mozilla/5.0 (compatible; Bingbot/2.0; +http://www.bing.com/bingbot.htm)" https://your-domain.com/
```

如果返回的不是 `HTTP/1.1 200 OK` 或 `HTTP/2 200`，而是 `403` / `444` / `503`（或跳转到 JS 质询页），就必须去防火墙白名单放行。

3. **Nginx / 后端把 SPA 空壳返回给了爬虫**：如果 `curl https://your-domain.com/` 拉回来的 HTML 里只有 `<div id="app"></div>` 和一堆 `<script>`，没有任何中文正文，大多数轻量级 AI 实时检索爬虫不会花几秒钟去跑无头浏览器渲染，直接判定你的页面为空白页。

> 快速自测：直接用 [免费网站 GEO 体检工具](https://geo.bbxxzs.top/check?from=github_docs_robots) 输入域名，可一次测完 `robots.txt` 对各大 AI 爬虫的放行状态与静态正文可读性。
