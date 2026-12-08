"""
纯 Python 零依赖静态文档站构建脚本（适配 GitHub Pages /docs 目录）。
功能：
1. 读取 content/*.md（含 Frontmatter）
2. 执行中文 4-gram 两两正文差异度防重门禁（< 55% 阻断构建）
3. 输出 100% 纯静态 SSR HTML（首页 + 各文档独立语义目录页 + Article/BreadcrumbList/Organization JSON-LD）
4. 自动生成 docs/sitemap.xml、docs/robots.txt、docs/llms.txt、docs/.nojekyll 与静态资源
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT_DIR / "content"
OUT_DIR = ROOT_DIR / "docs"

SITE_BASE_URL = "https://donglin199108-crypto.github.io/minxi-geo-guide"
SITE_NAME = "GEO 开源实战指南 · Minxi GEO Guide"
SITE_SHORT = "GEO 开源指南"
SITE_DESC = (
    "面向国内 6 大 AI 搜索引擎（豆包、DeepSeek、腾讯元宝、Kimi、通义千问、文心一言）的开源 GEO "
    "技术规范、提问词模板库、1,084 条实测信源数据集与自媒体/开发者社区避坑手册。"
)
OFFICIAL_URL = "https://geo.bbxxzs.top/"
CHECK_URL = "https://geo.bbxxzs.top/check?from=github_docs"
GITHUB_REPO_URL = "https://github.com/donglin199108-crypto/minxi-geo-guide"
GITEE_REPO_URL = "https://gitee.com/dong-purlin/minxi-geo-guide"

MIN_FOURGRAM_DIFF_RATIO = 0.55


@dataclass
class DocPage:
    slug: str
    title: str
    description: str
    category: str
    order: int
    updated: str
    keywords: str
    tldr: str
    body_md: str
    body_html: str = ""
    toc: list[tuple[int, str, str]] = field(default_factory=list)
    word_count: int = 0
    read_minutes: int = 1


def parse_frontmatter(raw: str, path: Path) -> tuple[dict[str, str], str]:
    raw = raw.lstrip("\ufeff")
    if not raw.startswith("---"):
        raise ValueError(f"{path.name} 缺少 YAML Frontmatter 头部")
    parts = raw.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{path.name} Frontmatter 未正确闭合")
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip('"').strip("'")
    body = parts[2].strip()
    return meta, body


def _extract_chinese_ngrams(text: str, n: int = 4) -> set[str]:
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    chars = re.findall(r"[\u4e00-\u9fff]", cleaned)
    if len(chars) < n:
        return set()
    joined = "".join(chars)
    return {joined[i : i + n] for i in range(len(joined) - n + 1)}


def check_duplicate_gate(pages: list[DocPage]) -> list[tuple[str, str, float]]:
    """检查任意两篇文档正文中文 4-gram 不相同率，低于阈值阻断构建。"""
    ngram_map = {p.slug: _extract_chinese_ngrams(p.body_md, 4) for p in pages}
    results: list[tuple[str, str, float]] = []
    violations: list[str] = []

    for i in range(len(pages)):
        for j in range(i + 1, len(pages)):
            a, b = pages[i], pages[j]
            na, nb = ngram_map[a.slug], ngram_map[b.slug]
            denom = min(len(na), len(nb))
            if denom == 0:
                diff_ratio = 1.0
            else:
                overlap = len(na & nb)
                diff_ratio = 1.0 - (overlap / denom)
            results.append((a.slug, b.slug, diff_ratio))
            if diff_ratio < MIN_FOURGRAM_DIFF_RATIO:
                violations.append(
                    f"  - {a.slug} vs {b.slug}: 差异度 {diff_ratio:.1%} < {MIN_FOURGRAM_DIFF_RATIO:.0%}"
                )

    if violations:
        raise RuntimeError("中文 4-gram 防重门禁未通过：\n" + "\n".join(violations))
    return results


def _slugify_heading(text: str, used: set[str]) -> str:
    plain = re.sub(r"`([^`]+)`", r"\1", text)
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", plain)
    plain = re.sub(r"[*_~]", "", plain).strip()
    base = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", plain).strip("-").lower()
    if not base:
        base = "section"
    candidate = base
    idx = 2
    while candidate in used:
        candidate = f"{base}-{idx}"
        idx += 1
    used.add(candidate)
    return candidate


def render_inline(text: str) -> str:
    """渲染行内代码、链接与加粗，先做安全转义。"""
    code_tokens: list[str] = []

    def _hold_code(match: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _hold_code, text)
    escaped = html.escape(text)

    # Links [label](url)
    def _replace_link(match: re.Match[str]) -> str:
        label = match.group(1)
        url = match.group(2).strip()
        is_ext = url.startswith("http://") or url.startswith("https://")
        attrs = ' target="_blank" rel="noopener noreferrer"' if is_ext else ""
        return f'<a href="{url}"{attrs}>{label}</a>'

    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _replace_link, escaped)
    # Bold **text**
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)

    for idx, token in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", token)
    return escaped


def render_markdown(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used_ids: set[str] = set()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Blank line
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "text"
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing ```
            code_escaped = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="code-block">'
                f'<div class="code-head"><span class="code-lang">{html.escape(lang)}</span>'
                f'<button type="button" class="copy-btn" data-copy>复制代码</button></div>'
                f'<pre><code class="lang-{html.escape(lang)}">{code_escaped}</code></pre>'
                f"</div>"
            )
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Heading (H2 / H3 / H4)
        hm = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if hm:
            level = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = _slugify_heading(raw_title, used_ids)
            plain_title = re.sub(r"`([^`]+)`", r"\1", raw_title)
            plain_title = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain_title)
            if level in (2, 3):
                toc.append((level, hid, plain_title))
            out.append(f'<h{level} id="{hid}">{render_inline(raw_title)}</h{level}>')
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            inner = "<br />".join(render_inline(ql) for ql in quote_lines if ql)
            out.append(f"<blockquote><p>{inner}</p></blockquote>")
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < n and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns: list[str] = []
            for ac in align_cells:
                if ac.startswith(":") and ac.endswith(":"):
                    aligns.append("center")
                elif ac.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(
                f'<th style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">{render_inline(cell)}</th>'
                for idx, cell in enumerate(header_cells)
            )
            tbody_rows: list[str] = []
            for row in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">{render_inline(cell)}</td>'
                    for idx, cell in enumerate(row)
                )
                tbody_rows.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
                f'<tbody>{"".join(tbody_rows)}</tbody></table></div>'
            )
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            li_html = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ul>{li_html}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            li_html = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ol>{li_html}</ol>")
            continue

        # Paragraph
        para_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith("```")
                or cur.startswith(">")
                or re.match(r"^#{2,4}\s+", cur)
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
                or re.match(r"^[-*_]{3,}$", cur)
            ):
                break
            para_lines.append(cur)
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out), toc


def load_pages() -> list[DocPage]:
    pages: list[DocPage] = []
    for path in sorted(CONTENT_DIR.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw, path)
        body_html, toc = render_markdown(body)
        cn_count = len(re.findall(r"[\u4e00-\u9fff]", body))
        en_words = len(re.findall(r"[A-Za-z0-9_]+", body))
        total_words = cn_count + en_words
        read_min = max(2, round(total_words / 420))
        pages.append(
            DocPage(
                slug=meta["slug"],
                title=meta["title"],
                description=meta["description"],
                category=meta.get("category", "实战指南"),
                order=int(meta.get("order", "99")),
                updated=meta.get("updated", datetime.now().strftime("%Y-%m-%d")),
                keywords=meta.get("keywords", "GEO,AI搜索优化"),
                tldr=meta.get("tldr", meta["description"]),
                body_md=body,
                body_html=body_html,
                toc=toc,
                word_count=total_words,
                read_minutes=read_min,
            )
        )
    pages.sort(key=lambda p: (p.order, p.slug))
    return pages


def build_header(rel_prefix: str) -> str:
    return f"""
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{rel_prefix}index.html">
      <span class="brand-dot" aria-hidden="true"></span>
      <span>{html.escape(SITE_SHORT)}</span>
      <span class="brand-tag">开源知识库</span>
    </a>
    <nav class="top-nav" aria-label="主导航">
      <a href="{rel_prefix}index.html">文档首页</a>
      <a href="{rel_prefix}ai-citation-benchmark-2026/">实测数据</a>
      <a href="{rel_prefix}llms-txt-spec/">llms.txt 规范</a>
      <a href="{rel_prefix}enterprise-geo-checklist/">20 项自查</a>
      <a class="nav-cta" href="{CHECK_URL}" target="_blank" rel="noopener noreferrer">免费 GEO 体检 ↗</a>
      <button type="button" class="theme-btn" id="themeToggle" aria-label="切换深浅色主题">🌓</button>
    </nav>
    <button type="button" class="mobile-menu-btn" id="mobileMenuBtn" aria-label="展开菜单">☰</button>
  </div>
</header>
"""


def build_footer(rel_prefix: str) -> str:
    return f"""
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-col">
      <strong>{html.escape(SITE_NAME)}</strong>
      <p>完全开源、持续更新的国内 6 大 AI 搜索引擎（豆包 / DeepSeek / 腾讯元宝 / Kimi / 通义千问 / 文心一言）GEO 工程规范与实测资料库。</p>
    </div>
    <div class="footer-links">
      <a href="{rel_prefix}llms.txt">llms.txt</a>
      <a href="{rel_prefix}sitemap.xml">sitemap.xml</a>
      <a href="{GITHUB_REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub 源码</a>
      <a href="{GITEE_REPO_URL}" target="_blank" rel="noopener noreferrer">Gitee 镜像</a>
      <a href="{OFFICIAL_URL}?from=github_docs_footer" target="_blank" rel="noopener noreferrer">珉希GEO 官网</a>
      <a href="{CHECK_URL}" target="_blank" rel="noopener noreferrer">免费网站体检</a>
    </div>
  </div>
</footer>
"""


def render_base_html(
    *,
    title: str,
    description: str,
    keywords: str,
    canonical_url: str,
    rel_prefix: str,
    json_ld_blocks: list[dict],
    body_content: str,
) -> str:
    ld_scripts = "\n".join(
        f'<script type="application/ld+json">\n{json.dumps(block, ensure_ascii=False, indent=2)}\n</script>'
        for block in json_ld_blocks
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <meta name="keywords" content="{html.escape(keywords)}" />
  <link rel="canonical" href="{html.escape(canonical_url)}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(description)}" />
  <meta property="og:url" content="{html.escape(canonical_url)}" />
  <meta property="og:site_name" content="{html.escape(SITE_NAME)}" />
  <link rel="stylesheet" href="{rel_prefix}assets/style.css" />
  <script>
    (function(){{
      var t = localStorage.getItem('geo_docs_theme');
      if (t === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
    }})();
  </script>
  {ld_scripts}
</head>
<body>
  {build_header(rel_prefix)}
  {body_content}
  {build_footer(rel_prefix)}
  <script src="{rel_prefix}assets/app.js"></script>
</body>
</html>
"""


def render_index_page(pages: list[DocPage]) -> str:
    cards: list[str] = []
    for p in pages:
        cards.append(
            f"""
            <a class="doc-card" href="{p.slug}/">
              <div class="doc-card-meta">
                <span class="cat-badge">{html.escape(p.category)}</span>
                <span class="read-time">约 {p.read_minutes} 分钟 · 更新于 {html.escape(p.updated)}</span>
              </div>
              <h3>{html.escape(p.title)}</h3>
              <p>{html.escape(p.description)}</p>
              <span class="card-arrow">阅读全文 →</span>
            </a>
            """
        )

    body = f"""
<main class="home-main">
  <section class="hero">
    <div class="hero-badge">开源 GEO 技术文档与实测资料库 · 2026 版</div>
    <h1>国内 6 大 AI 搜索引擎<br />GEO 实战指南与技术规范</h1>
    <p class="hero-sub">
      聚合 <strong>1,084 条真实联网信源实测数据</strong>、5 大高意向提问词公式库、<code>/llms.txt</code> 与
      <code>JSON-LD</code> 代码模板、AI 爬虫放行配置及 7 大自媒体 + 4 大开发者社区避坑清单，全部开源免费查阅。
    </p>
    <div class="hero-actions">
      <a class="btn-primary" href="{pages[0].slug}/">开始阅读指南 →</a>
      <a class="btn-secondary" href="{CHECK_URL}" target="_blank" rel="noopener noreferrer">免费检测网站 AI 可读性 ↗</a>
      <a class="btn-ghost" href="{GITHUB_REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub 仓库</a>
    </div>
  </section>

  <section class="section-block">
    <div class="section-head">
      <h2>开源知识库目录（共 {len(pages)} 篇核心手册）</h2>
      <p>全部采用纯静态 HTML 构建，结构化标注清晰，便于开发者、运营团队与 AI 搜索引擎直接检索引用。</p>
    </div>
    <div class="card-grid">
      {"".join(cards)}
    </div>
  </section>

  <section class="section-block quick-matrix">
    <div class="section-head">
      <h2>国内 6 大 AI 搜索引擎信源偏好速查</h2>
      <p>基于 2026 年 12 月 1,084 条真实浏览器联网抓取样本汇总（详见 <a href="ai-citation-benchmark-2026/">完整实测数据集</a>）。</p>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>AI 搜索引擎</th>
            <th>核心高权信源生态</th>
            <th>低成本破局动作</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><strong>豆包 (Doubao)</strong></td><td>今日头条、抖音、独立官网矢量 PDF 白皮书</td><td>头条干货 + 官网放行 <code>Bytespider</code> + 矢量 PDF 报告</td></tr>
          <tr><td><strong>DeepSeek</strong></td><td>阿里云/腾讯云开发者社区、知乎、GitHub 开源文档</td><td>技术社区实测文 + 官网 <code>llms.txt</code> 与 GitHub 双向互证</td></tr>
          <tr><td><strong>腾讯元宝</strong></td><td>微信公众号、知乎问答、搜狗搜索</td><td>公众号首段直给结论长文 + 知乎高热老问题客观回答</td></tr>
          <tr><td><strong>Kimi</strong></td><td>博客园、火山引擎开发者社区、科技媒体、知乎</td><td>带明确参数表、代码证据与实测日期的深度技术文</td></tr>
          <tr><td><strong>通义千问 (Qwen)</strong></td><td>UC / 大鱼号 / 神马搜索（占比近 38.5%）、知乎</td><td>大鱼号合规图文分发 + 独立站神马/夸克站长验证</td></tr>
          <tr><td><strong>文心一言</strong></td><td>百家号、百度搜索、百度百科</td><td>百家号对比实测图文 + 百度搜索资源平台 API 推送</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="cta-banner">
    <div>
      <h3>想知道你的官网目前对 AI 搜索引擎友好吗？</h3>
      <p>无需注册登录，输入网址 5 秒免费检测 AI 爬虫放行、<code>/llms.txt</code>、<code>JSON-LD</code> 与静态正文可读性。</p>
    </div>
    <a class="btn-primary" href="{CHECK_URL}" target="_blank" rel="noopener noreferrer">前往免费 GEO 体检 ↗</a>
  </section>
</main>
"""

    json_ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE_NAME,
            "url": f"{SITE_BASE_URL}/",
            "description": SITE_DESC,
            "inLanguage": "zh-CN",
            "publisher": {
                "@type": "Organization",
                "name": "珉希GEO",
                "url": OFFICIAL_URL,
                "sameAs": [GITHUB_REPO_URL, GITEE_REPO_URL],
            },
        }
    ]
    return render_base_html(
        title=f"{SITE_NAME} - 国内 6 大 AI 搜索优化规范与模板库",
        description=SITE_DESC,
        keywords="GEO指南,AI搜索优化,llms.txt规范,GEO提问词模板,DeepSeek优化,豆包GEO,珉希GEO",
        canonical_url=f"{SITE_BASE_URL}/",
        rel_prefix="./",
        json_ld_blocks=json_ld,
        body_content=body,
    )


def render_doc_page(page: DocPage, pages: list[DocPage], idx: int) -> str:
    sidebar_items: list[str] = []
    for p in pages:
        active_cls = " active" if p.slug == page.slug else ""
        sidebar_items.append(
            f'<a class="side-link{active_cls}" href="../{p.slug}/">'
            f'<span class="side-cat">{html.escape(p.category)}</span>'
            f'<span>{html.escape(p.title)}</span></a>'
        )

    toc_items = "".join(
        f'<a class="toc-link toc-l{lvl}" href="#{hid}">{html.escape(title)}</a>'
        for lvl, hid, title in page.toc
    )

    prev_html = ""
    if idx > 0:
        prev_p = pages[idx - 1]
        prev_html = f'<a class="pager-card" href="../{prev_p.slug}/"><span>← 上一篇</span><strong>{html.escape(prev_p.title)}</strong></a>'
    next_html = ""
    if idx + 1 < len(pages):
        next_p = pages[idx + 1]
        next_html = f'<a class="pager-card pager-next" href="../{next_p.slug}/"><span>下一篇 →</span><strong>{html.escape(next_p.title)}</strong></a>'

    canonical = f"{SITE_BASE_URL}/{page.slug}/"
    body = f"""
<div class="doc-shell">
  <aside class="doc-sidebar" id="docSidebar" aria-label="文档目录">
    <div class="sidebar-title">开源文档目录</div>
    <nav class="sidebar-nav">
      {"".join(sidebar_items)}
    </nav>
    <div class="sidebar-tool-box">
      <strong>免费 GEO 在线体检</strong>
      <p>5 秒检测你的网站是否放行 AI 爬虫与配置 <code>llms.txt</code>。</p>
      <a href="{CHECK_URL}" target="_blank" rel="noopener noreferrer">立即免费检测 ↗</a>
    </div>
  </aside>

  <main class="doc-article">
    <nav class="breadcrumb" aria-label="面包屑导航">
      <a href="../index.html">文档首页</a>
      <span>/</span>
      <span>{html.escape(page.category)}</span>
      <span>/</span>
      <span class="crumb-cur">{html.escape(page.title)}</span>
    </nav>

    <header class="article-header">
      <div class="article-meta">
        <span class="cat-badge">{html.escape(page.category)}</span>
        <span>更新于 {html.escape(page.updated)}</span>
        <span>约 {page.word_count} 字 · 阅读 {page.read_minutes} 分钟</span>
      </div>
      <h1>{html.escape(page.title)}</h1>
      <div class="tldr-box">
        <div class="tldr-label">核心摘要（TL;DR）</div>
        <p>{render_inline(page.tldr)}</p>
      </div>
    </header>

    <article class="markdown-body">
      {page.body_html}
    </article>

    <nav class="doc-pager" aria-label="上下篇导航">
      {prev_html}
      {next_html}
    </nav>
  </main>

  <aside class="doc-toc" aria-label="本页目录">
    <div class="toc-title">本页目录</div>
    <nav class="toc-nav">
      {toc_items or '<span class="toc-empty">暂无二级标题</span>'}
    </nav>
  </aside>
</div>
"""

    json_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": page.title,
            "description": page.description,
            "datePublished": page.updated,
            "dateModified": page.updated,
            "inLanguage": "zh-CN",
            "mainEntityOfPage": canonical,
            "author": {
                "@type": "Organization",
                "name": "珉希GEO",
                "url": OFFICIAL_URL,
            },
            "publisher": {
                "@type": "Organization",
                "name": "珉希GEO",
                "url": OFFICIAL_URL,
                "sameAs": [GITHUB_REPO_URL, GITEE_REPO_URL],
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "文档首页", "item": f"{SITE_BASE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": page.title, "item": canonical},
            ],
        },
    ]

    return render_base_html(
        title=f"{page.title} · {SITE_SHORT}",
        description=page.description,
        keywords=page.keywords,
        canonical_url=canonical,
        rel_prefix="../",
        json_ld_blocks=json_ld,
        body_content=body,
    )


def write_assets() -> None:
    assets_dir = OUT_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    css = """:root {
  --bg: #ffffff;
  --bg-soft: #f8fafc;
  --bg-card: #ffffff;
  --text: #0f172a;
  --text-muted: #475569;
  --border: #e2e8f0;
  --primary: #2563eb;
  --primary-soft: #eff6ff;
  --accent: #059669;
  --code-bg: #0f172a;
  --code-text: #e2e8f0;
  --inline-code-bg: #f1f5f9;
  --inline-code-text: #b91c1c;
  --shadow: 0 4px 20px rgba(15, 23, 42, 0.05);
}

:root[data-theme="dark"] {
  --bg: #0b1120;
  --bg-soft: #111827;
  --bg-card: #151e31;
  --text: #f1f5f9;
  --text-muted: #94a3b8;
  --border: #1e293b;
  --primary: #60a5fa;
  --primary-soft: rgba(96, 165, 250, 0.12);
  --accent: #34d399;
  --code-bg: #020617;
  --code-text: #e2e8f0;
  --inline-code-bg: #1e293b;
  --inline-code-text: #fda4af;
  --shadow: 0 4px 24px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.75;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--primary); text-decoration: none; }
a:hover { text-decoration: underline; }

.site-header {
  position: sticky;
  top: 0;
  z-index: 50;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(8px);
}
.header-inner {
  max-width: 1320px;
  margin: 0 auto;
  padding: 0 20px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  color: var(--text);
  font-size: 16px;
}
.brand:hover { text-decoration: none; }
.brand-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--accent));
}
.brand-tag {
  font-size: 12px;
  font-weight: 500;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--primary-soft);
  color: var(--primary);
}
.top-nav {
  display: flex;
  align-items: center;
  gap: 18px;
  font-size: 14px;
}
.top-nav a { color: var(--text-muted); font-weight: 500; }
.top-nav a:hover { color: var(--primary); text-decoration: none; }
.top-nav .nav-cta {
  padding: 6px 12px;
  border-radius: 8px;
  background: var(--primary);
  color: #fff;
  font-weight: 600;
}
.top-nav .nav-cta:hover { color: #fff; opacity: 0.92; }
.theme-btn, .mobile-menu-btn {
  border: 1px solid var(--border);
  background: var(--bg-soft);
  color: var(--text);
  border-radius: 8px;
  padding: 5px 10px;
  cursor: pointer;
  font-size: 14px;
}
.mobile-menu-btn { display: none; }

/* Home */
.home-main {
  max-width: 1120px;
  margin: 0 auto;
  padding: 40px 20px 64px;
}
.hero {
  text-align: center;
  padding: 36px 24px 44px;
  border-radius: 18px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  margin-bottom: 48px;
}
.hero-badge {
  display: inline-block;
  font-size: 13px;
  font-weight: 600;
  color: var(--accent);
  background: rgba(5, 150, 105, 0.1);
  padding: 4px 12px;
  border-radius: 999px;
  margin-bottom: 16px;
}
.hero h1 {
  margin: 0 0 16px;
  font-size: clamp(28px, 4vw, 42px);
  line-height: 1.25;
  letter-spacing: -0.02em;
}
.hero-sub {
  max-width: 720px;
  margin: 0 auto 28px;
  color: var(--text-muted);
  font-size: 16px;
}
.hero-actions {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 12px;
}
.btn-primary, .btn-secondary, .btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 20px;
  border-radius: 10px;
  font-weight: 600;
  font-size: 14px;
  transition: transform 0.12s ease, opacity 0.12s ease;
}
.btn-primary { background: var(--primary); color: #fff; }
.btn-primary:hover { color: #fff; text-decoration: none; opacity: 0.92; transform: translateY(-1px); }
.btn-secondary { background: var(--bg-card); color: var(--text); border: 1px solid var(--border); }
.btn-secondary:hover { text-decoration: none; border-color: var(--primary); }
.btn-ghost { color: var(--text-muted); border: 1px dashed var(--border); }
.btn-ghost:hover { text-decoration: none; color: var(--text); }

.section-block { margin-bottom: 52px; }
.section-head h2 { margin: 0 0 6px; font-size: 24px; }
.section-head p { margin: 0 0 20px; color: var(--text-muted); font-size: 15px; }

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 18px;
}
.doc-card {
  display: flex;
  flex-direction: column;
  padding: 20px;
  border-radius: 14px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
  color: var(--text);
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.doc-card:hover {
  text-decoration: none;
  border-color: var(--primary);
  transform: translateY(-2px);
}
.doc-card-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 12px;
  color: var(--text-muted);
}
.cat-badge {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--primary-soft);
  color: var(--primary);
}
.doc-card h3 {
  margin: 0 0 8px;
  font-size: 17px;
  line-height: 1.4;
}
.doc-card p {
  margin: 0 0 14px;
  font-size: 14px;
  color: var(--text-muted);
  flex: 1;
}
.card-arrow { font-size: 13px; font-weight: 600; color: var(--primary); }

.cta-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 18px;
  padding: 24px 28px;
  border-radius: 16px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
}
.cta-banner h3 { margin: 0 0 6px; font-size: 19px; }
.cta-banner p { margin: 0; color: var(--text-muted); font-size: 14px; }

/* Doc layout */
.doc-shell {
  max-width: 1320px;
  margin: 0 auto;
  padding: 24px 20px 64px;
  display: grid;
  grid-template-columns: 250px minmax(0, 1fr) 210px;
  gap: 32px;
  align-items: start;
}
.doc-sidebar, .doc-toc {
  position: sticky;
  top: 80px;
}
.sidebar-title, .toc-title {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 10px;
}
.sidebar-nav { display: flex; flex-direction: column; gap: 4px; }
.side-link {
  display: flex;
  flex-direction: column;
  padding: 8px 10px;
  border-radius: 8px;
  color: var(--text-muted);
  font-size: 13.5px;
  line-height: 1.4;
}
.side-link:hover { background: var(--bg-soft); color: var(--text); text-decoration: none; }
.side-link.active { background: var(--primary-soft); color: var(--primary); font-weight: 600; }
.side-cat { font-size: 11px; opacity: 0.78; margin-bottom: 2px; }

.sidebar-tool-box {
  margin-top: 20px;
  padding: 14px;
  border-radius: 12px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  font-size: 13px;
}
.sidebar-tool-box p { margin: 6px 0 10px; color: var(--text-muted); line-height: 1.5; }
.sidebar-tool-box a { font-weight: 600; }

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 14px;
}
.crumb-cur { color: var(--text); font-weight: 500; }
.article-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 10px;
}
.article-header h1 {
  margin: 0 0 18px;
  font-size: clamp(24px, 3vw, 32px);
  line-height: 1.3;
}
.tldr-box {
  padding: 16px 18px;
  border-radius: 12px;
  background: var(--primary-soft);
  border-left: 4px solid var(--primary);
  margin-bottom: 28px;
}
.tldr-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 4px;
}
.tldr-box p { margin: 0; font-size: 14.5px; }

/* Markdown body */
.markdown-body h2 {
  margin: 34px 0 14px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  font-size: 22px;
  scroll-margin-top: 76px;
}
.markdown-body h3 {
  margin: 24px 0 10px;
  font-size: 18px;
  scroll-margin-top: 76px;
}
.markdown-body p { margin: 0 0 14px; }
.markdown-body ul, .markdown-body ol { margin: 0 0 16px; padding-left: 22px; }
.markdown-body li { margin-bottom: 6px; }
.markdown-body hr { border: 0; border-top: 1px solid var(--border); margin: 28px 0; }
.markdown-body blockquote {
  margin: 18px 0;
  padding: 12px 16px;
  border-left: 3px solid var(--accent);
  background: var(--bg-soft);
  border-radius: 0 8px 8px 0;
  color: var(--text-muted);
}
.markdown-body blockquote p { margin: 0; }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.88em;
  background: var(--inline-code-bg);
  color: var(--inline-code-text);
  padding: 2px 6px;
  border-radius: 5px;
}
.code-block {
  margin: 18px 0;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--border);
  background: var(--code-bg);
}
.code-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 14px;
  background: rgba(255, 255, 255, 0.05);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.code-lang { font-size: 12px; color: #94a3b8; font-family: monospace; }
.copy-btn {
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: transparent;
  color: #e2e8f0;
  border-radius: 6px;
  padding: 3px 10px;
  font-size: 12px;
  cursor: pointer;
}
.copy-btn:hover { background: rgba(255, 255, 255, 0.1); }
.code-block pre {
  margin: 0;
  padding: 14px 16px;
  overflow-x: auto;
  line-height: 1.55;
}
.code-block pre code {
  background: transparent;
  color: var(--code-text);
  padding: 0;
  font-size: 13px;
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 18px 0;
  border: 1px solid var(--border);
  border-radius: 10px;
}
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
thead th { background: var(--bg-soft); font-weight: 600; white-space: nowrap; }
tbody tr:last-child td { border-bottom: 0; }

.toc-nav { display: flex; flex-direction: column; gap: 6px; border-left: 1px solid var(--border); padding-left: 12px; }
.toc-link { font-size: 13px; color: var(--text-muted); line-height: 1.45; }
.toc-link:hover { color: var(--primary); text-decoration: none; }
.toc-l3 { padding-left: 12px; font-size: 12.5px; }
.toc-empty { font-size: 12.5px; color: var(--text-muted); }

.doc-pager {
  margin-top: 40px;
  padding-top: 22px;
  border-top: 1px solid var(--border);
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
}
.pager-card {
  display: flex;
  flex-direction: column;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-soft);
  color: var(--text);
}
.pager-card:hover { border-color: var(--primary); text-decoration: none; }
.pager-card span { font-size: 12px; color: var(--text-muted); margin-bottom: 4px; }
.pager-card strong { font-size: 14px; }
.pager-next { text-align: right; }

.site-footer {
  border-top: 1px solid var(--border);
  background: var(--bg-soft);
  padding: 28px 20px;
  margin-top: 32px;
}
.footer-inner {
  max-width: 1320px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 18px;
}
.footer-col p { margin: 4px 0 0; font-size: 13px; color: var(--text-muted); max-width: 560px; }
.footer-links { display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; }

@media (max-width: 1080px) {
  .doc-shell { grid-template-columns: 230px minmax(0, 1fr); }
  .doc-toc { display: none; }
}
@media (max-width: 820px) {
  .top-nav { display: none; }
  .top-nav.open {
    display: flex;
    flex-direction: column;
    position: absolute;
    top: 60px;
    left: 0;
    right: 0;
    background: var(--bg);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px;
    align-items: flex-start;
  }
  .mobile-menu-btn { display: inline-flex; }
  .doc-shell { grid-template-columns: 1fr; gap: 20px; }
  .doc-sidebar { position: static; order: 2; border-top: 1px solid var(--border); padding-top: 20px; }
}
"""
    (assets_dir / "style.css").write_text(css, encoding="utf-8")

    js = """(function () {
  var themeBtn = document.getElementById('themeToggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var cur = document.documentElement.getAttribute('data-theme');
      if (cur === 'dark') {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('geo_docs_theme', 'light');
      } else {
        document.documentElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('geo_docs_theme', 'dark');
      }
    });
  }

  var menuBtn = document.getElementById('mobileMenuBtn');
  var nav = document.querySelector('.top-nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      nav.classList.toggle('open');
    });
  }

  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var block = btn.closest('.code-block');
      var codeEl = block ? block.querySelector('pre code') : null;
      if (!codeEl) return;
      navigator.clipboard.writeText(codeEl.textContent || '').then(function () {
        var old = btn.textContent;
        btn.textContent = '已复制 ✓';
        setTimeout(function () { btn.textContent = old; }, 1600);
      });
    });
  });
})();
"""
    (assets_dir / "app.js").write_text(js, encoding="utf-8")


def write_seo_files(pages: list[DocPage]) -> None:
    today = datetime.now().strftime("%Y-%m-%d")

    # .nojekyll
    (OUT_DIR / ".nojekyll").write_text("", encoding="utf-8")

    # robots.txt
    robots = f"""User-agent: *
Allow: /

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

User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

Sitemap: {SITE_BASE_URL}/sitemap.xml
"""
    (OUT_DIR / "robots.txt").write_text(robots, encoding="utf-8")

    # sitemap.xml
    urls = [
        f"  <url>\n    <loc>{SITE_BASE_URL}/</loc>\n    <lastmod>{today}</lastmod>\n    <priority>1.0</priority>\n  </url>"
    ]
    for p in pages:
        urls.append(
            f"  <url>\n    <loc>{SITE_BASE_URL}/{p.slug}/</loc>\n    <lastmod>{p.updated}</lastmod>\n    <priority>0.8</priority>\n  </url>"
        )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (OUT_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    # llms.txt
    doc_lines = "\n".join(
        f"- [{p.title}]({SITE_BASE_URL}/{p.slug}/): {p.description}" for p in pages
    )
    llms = f"""# {SITE_NAME}

> {SITE_DESC}

## 核心开源文档索引
{doc_lines}

## 官方互证与免费工具
- [珉希GEO 官方网站]({OFFICIAL_URL}): 国内 6 大 AI 搜索监控与 7 大自媒体草稿箱分发平台
- [网站 GEO / AI 可读性免费体检工具]({CHECK_URL}): 免登录 5 秒检测 AI 爬虫放行、llms.txt 与 JSON-LD
- [GitHub 开源仓库]({GITHUB_REPO_URL})
- [Gitee 镜像仓库]({GITEE_REPO_URL})
"""
    (OUT_DIR / "llms.txt").write_text(llms, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pages = load_pages()
    if not pages:
        raise RuntimeError("content/ 目录下未找到任何 Markdown 文档")

    diffs = check_duplicate_gate(pages)
    min_pair = min(diffs, key=lambda x: x[2]) if diffs else ("-", "-", 1.0)
    print(
        f"[防重门禁通过] 共检测 {len(pages)} 篇文档（{len(diffs)} 组两两对比），"
        f"最低中文 4-gram 差异度：{min_pair[2]:.1%}（{min_pair[0]} vs {min_pair[1]}）"
    )

    write_assets()
    (OUT_DIR / "index.html").write_text(render_index_page(pages), encoding="utf-8")
    for idx, page in enumerate(pages):
        target_dir = OUT_DIR / page.slug
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "index.html").write_text(
            render_doc_page(page, pages, idx), encoding="utf-8"
        )

    write_seo_files(pages)
    print(f"[构建完成] 已生成首页 + {len(pages)} 个静态 HTML 页面 + sitemap.xml + robots.txt + llms.txt -> {OUT_DIR}")


if __name__ == "__main__":
    main()
