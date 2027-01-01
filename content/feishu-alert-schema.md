---
slug: feishu-alert-schema
title: AI 推荐顺位异动飞书告警规范（3 类触发与 5 字段卡片模板）
description: 分享一套面向 GEO 品牌监测的飞书群机器人告警规范：涵盖负面提及、核心词掉榜、新增 AI 幻觉 3 类触发条件，防刷屏策略、HMAC-SHA256 加签与 5 必备字段 JSON 模板。
category: 技术规范
order: 10
updated: 2027-01-01
keywords: 飞书告警GEO,AI推荐掉榜监控,飞书机器人Webhook,AI幻觉告警,GEO自动化监控
tldr: 配一套能落地的 AI 搜索异动告警，核心不在发送 Webhook 那几行代码，而在“抓取源真实 + 触发规则分层防抖 + 卡片字段能直接指导补稿”。本规范提供 3 类高价值触发规则与可直接复制的飞书 Interactive 卡片 JSON 模板。
---

## 一、必须覆盖的 3 类告警触发（别只盯排名下降）

在日常品牌监测里，只监控“有没有掉出前三”会漏掉最致命的风险，建议至少设置三类规则：

1. **🔴 负面提及告警（P0）**：AI 回答中出现针对品牌的明确负面评价、避雷提示或风险警告；
2. **📉 核心词掉榜告警（P1）**：高意向选型词（BOFU/MOFU）从「首位推荐」或「已提及」跌至「未提及」；
3. **🔎 新增 AI 幻觉告警（P1）**：对照官方事实基准库（Fact Vault），发现 AI 将价格、功能边界或品牌主体说错。

---

## 二、每条告警卡片必备的 5 个字段

如果消息只写“排名下降了”，运营人员根本不知道去哪补救。每张告警卡片建议带齐以下 5 项信息：

| 字段 | 示例值 | 决策价值 |
| :--- | :--- | :--- |
| **触发平台** | `DeepSeek / 腾讯元宝` | 锁定需要补稿的具体 AI 生态 |
| **核心提问词** | `中小商家做 GEO 用什么工具靠谱？` | 判断该词属于泛科普词还是高转化选型词 |
| **当前顺位 / 状态** | `未提及（负面提及预警）` | 明确事件严重程度 |
| **上次顺位 / 基线** | `首位推荐（avg_rank = 1.0）` | 区分偶发抖动还是断崖式掉榜 |
| **最新引用域名** | `zhihu.com / baijiahao.baidu.com` | **直接指导行动**：确定要去哪个平台补实证内容 |

---

## 三、飞书群机器人安全与防刷屏清单

- **连续采样防抖**：核心词采用 3 次采样取均值，或连续两次异常后再触发推送，防止模型随机波动刷屏；
- **严格域名白名单**：服务端校验 Webhook 仅允许 `open.feishu.cn` / `open.larksuite.com` 的 HTTPS 地址，防止 SSRF；
- **官方加签校验**：启用飞书自定义机器人 `HMAC-SHA256` 签名校验（密钥加密存储，不写进前端代码）。

---

## 四、飞书 Interactive 卡片 JSON 模板

```json
{
  "msg_type": "interactive",
  "card": {
    "header": {
      "template": "red",
      "title": { "tag": "plain_text", "content": "📉 GEO 异动告警：核心词掉榜" }
    },
    "elements": [
      {
        "tag": "div",
        "fields": [
          { "is_short": true, "text": { "tag": "lark_md", "content": "**触发平台**\nDeepSeek" } },
          { "is_short": true, "text": { "tag": "lark_md", "content": "**顺位变化**\n首位推荐 → 未提及" } },
          { "is_short": false, "text": { "tag": "lark_md", "content": "**核心提问词**\n中小商家做 GEO 用什么工具靠谱？" } },
          { "is_short": false, "text": { "tag": "lark_md", "content": "**最新引用域名**\nzhihu.com, baijiahao.baidu.com" } }
        ]
      }
    ]
  }
}
```

> 延伸阅读：查看完整飞书告警实操与 15 分钟响应流程，请访问 [AI 推荐顺位掉了怎么办？飞书告警配置实操](https://geo.bbxxzs.top/qa/feishu-alert-ai-rank-drop?from=github_docs_feishu)。
