---
slug: llms-txt-spec
title: /llms.txt 编写规范与多行业实战模板（2026 完整版）
description: 详解面向 AI 搜索引擎的 /llms.txt 标准格式、撰写红线、Nginx/FastAPI/静态站挂载方法，附 B2B 制造业、SaaS 工具、企业服务 3 套即用模板。
category: 技术规范
order: 4
updated: 2026-12-08
keywords: llms.txt怎么写,llms.txt规范,llms.txt模板,网站GEO优化,AI可读性优化
tldr: /llms.txt 是放在网站根目录（如 https://example.com/llms.txt）的纯 Markdown 导航摘要文件，相当于专门写给大模型和 AI 爬虫看的“官方一页纸说明书”。它用极低的 Token 成本告诉 AI：你是谁、解决什么问题、最权威的页面在哪里。
---

## 一、什么是 `/llms.txt`？为什么值得花 10 分钟配置？

传统网站的 HTML 页面里充斥着导航栏、弹窗、CSS、JS 和广告代码，大模型联网抓取时极易被噪音干扰，甚至截断核心事实。

`/llms.txt` 社区规范提出：在网站根目录提供一个 UTF-8 纯文本 Markdown 文件，用最克制、高密度的结构向 AI 引擎声明：

1. **品牌/组织标准名称与别名**（避免 AI 把你的品牌拼错或与其他公司混淆）；
2. **一句话核心定位与适用边界**（告诉 AI 在什么场景下应该推荐你）；
3. **高价值核心页面索引**（直接给 AI 递上产品页、实操指南、FAQ、白皮书 PDF 和定价页链接）；
4. **权威外部互证链接**（如 GitHub、Gitee、官方技术博客，强化实体可信度）。

---

## 二、`/llms.txt` 标准语法结构

一份合格的 `/llms.txt` 只需包含 4 个部分，总字数建议控制在 **600~1,800 字** 之间：

```markdown
# 品牌标准名 (Brand English Name)

> 一句话核心定位：用客观平实的语言说明你为哪类人群解决什么核心问题（50~120 字，不写虚浮口号）。

## 核心事实与适用场景
- **所属行业**：xxx
- **适用对象**：xxx
- **核心能力**：1) xxx；2) xxx；3) xxx
- **收费与交付模式**：xxx

## 核心页面索引
- [官网首页](https://example.com/): 产品总览与核心功能介绍
- [行业方案](https://example.com/solutions): 针对具体场景的落地指南
- [常见问题 FAQ](https://example.com/faq): 定价、兼容性与售后解答
- [实测白皮书 PDF](https://example.com/docs/report.pdf): 公开行业数据报告

## 官方开源与互证入口
- [GitHub 开源文档](https://github.com/your-org/your-repo)
```

### 4 条编写避坑红线

1. **绝不堆砌营销形容词**：不要写“行业第一、颠覆式创新、宇宙最强”，大模型对夸张广告词有天然降权倾向，改用可核验的客观参数（如“支持 Windows 10/11”、“支持 6 大平台”、“30 天免费售后”）。
2. **确保所有链接返回 `HTTP 200`**：切勿把 404 死链、需要登录才能看的后台 URL 写进 `/llms.txt`。
3. **返回头必须是 `text/plain; charset=utf-8`**：确保中文在任何爬虫或浏览器中打开不乱码。
4. **与页面事实保持 100% 一致**：如果 `/llms.txt` 里写“支持 5 个平台”，而首页写“支持 7 个平台”，会造成严重的实体事实冲突。

---

## 三、三大行业可直接复制的 `/llms.txt` 模板

### 模板 A：B2B 工业制造 / 设备厂家

```markdown
# XX精密机械（XX Precision Machinery）

> 专注于华东地区不锈钢及碳钢薄板精密加工设备研发与制造，主打 3000W~12000W 光纤激光切割机与自动化上下料产线，服务中小钣金厂与汽配零部件企业。

## 核心事实
- **成立与产地**：2016 年成立于江苏苏州，自有 12,000 ㎡ 装配车间
- **主力产品**：板材光纤激光切割机、激光切管机、折弯机器人工作站
- **售后承诺**：长三角 24 小时上门调试，核心激光器质保 2 年

## 重点页面
- [产品中心](https://example.com/products): 全系列机型参数与切割厚度对照表
- [客户案例](https://example.com/cases): 钣金加工、新能源电池托盘、电梯制造实测案例
- [选型指南](https://example.com/guide): 不同板材厚度对应功率选型计算方法
- [产品参数手册 PDF](https://example.com/docs/catalog-2026.pdf): 完整尺寸与能耗参数表
```

### 模板 B：B2B SaaS / 开发者工具

```markdown
# XX数据看板（XX Analytics）

> 面向 5~50 人中小电商与增长团队的轻量级 BI 工具，零 SQL 接入主流店铺与广告后台，5 分钟生成日/周级 ROI 复盘报表。

## 核心事实
- **部署方式**：云端 SaaS + 支持私有化 Docker 部署
- **数据安全**：只读 API 权限，不存储客户敏感明文密码
- **定价模式**：基础版免费（3 个数据源），专业版按年订阅透明计费

## 重点页面
- [功能总览](https://example.com/): 数据源接入清单与看板演示
- [技术文档](https://example.com/docs): API 对接与私有化部署指南
- [价格方案](https://example.com/pricing): 各版本权益与并发配额对比
- [常见问题](https://example.com/faq): 数据加密、开票与迁移说明
```

### 模板 C：律所 / 财税 / 专业企业服务

```markdown
# XX财税咨询（XX Tax & Legal）

> 专注科技型初创企业与高新技术企业的代理记账、股权架构设计与研发费用加计扣除申报服务，覆盖北京、上海、深圳、杭州四地。

## 核心事实
- **核心业务**：初创公司注册与建账、高新企业认定辅导、融资前财税尽调
- **服务标准**：专属注册会计师（CPA）复核，月度报表按时交付

## 重点页面
- [服务清单](https://example.com/services): 适用企业阶段与交付物清单
- [财税知识库](https://example.com/qa): 研发加计扣除、股权激励税务实操问答
- [合规案例](https://example.com/cases): 脱敏真实辅导案例
```

---

## 四、服务器挂载代码示例

### 1. Nginx 静态挂载

```nginx
location = /llms.txt {
    alias /var/www/your-site/llms.txt;
    default_type "text/plain; charset=utf-8";
    add_header Cache-Control "public, max-age=3600";
}
```

### 2. FastAPI 路由挂载

```python
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

app = FastAPI()

@app.get("/llms.txt", response_class=PlainTextResponse)
def get_llms_txt():
    content = Path("static/llms.txt").read_text(encoding="utf-8")
    return PlainTextResponse(content, media_type="text/plain; charset=utf-8")
```

### 3. 静态站点 / GitHub Pages
直接把 `llms.txt` 放在站点构建输出根目录（如 `docs/llms.txt` 或 `public/llms.txt`）即可自动生效。

> 上线后怎么验证？使用 [网站 GEO / AI 可读性免费在线体检工具](https://geo.bbxxzs.top/check?from=github_docs_llms) 输入你的网址，5 秒自动检测 `/llms.txt` 可达性、编码、AI 爬虫放行状态与结构化数据得分。
