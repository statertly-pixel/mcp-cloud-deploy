---
name: price-compare
description: "Multi-platform e-commerce price comparison via Playwright automation"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [shopping, price, comparison, ecommerce]
category: productivity
    source: reasonix-migration
---
# Skill: price-compare — 多平台电商比价

使用 Playwright 浏览器自动化，在拼多多、京东、淘宝、抖音四个电商平台搜索商品价格，输出比价表。

## 触发条件

- 用户问「XXX多少钱」「帮我比价」「查一下XXX在各平台的价格」
- 用户指定商品名称想对比价格

## 用法

```
/price-compare <商品名称> [--platform jd|taobao|pdd|douyin|all] [--count 3-5]
```

默认 `--platform all`，`--count 3`。

## 行为步骤

### 1. 解析查询
提取商品名称、目标平台、结果数量。

### 2. 京东（jd）
- URL：`https://search.jd.com/Search?keyword=<商品>&enc=utf-8`
- Playwright 导航 → 等待 3s → browser_snapshot
- 提取：商品标题、价格、店铺名、链接
- 取前 N 条

### 3. 淘宝（taobao）
- URL：`https://s.taobao.com/search?q=<商品>`
- Playwright 导航 → 处理登录弹窗（尝试关闭）
- 等待 3-5s → browser_snapshot
- 提取：标题、价格、店铺、付款人数
- 若触发滑块验证 → 标记 🛡️ 跳过

### 4. 拼多多（pdd）
- URL：`https://mobile.yangkeduo.com/search_result.html?search_key=<商品>`
- 使用移动版域名，反爬较弱
- Playwright 设置移动 viewport (375x812)
- 提取：标题、价格（拼单价）、已拼数量、百亿补贴标签

### 5. 抖音电商（douyin）
- URL：`https://www.douyin.com/search/<商品>?type=product`
- 重度 JS 渲染，等待 5-8s
- 可能需要切换到「商品」tab
- 提取：标题、价格、销量、店铺名

### 6. 组装比价表

```
🛒 比价报告：<商品名称>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
平台     价格        店铺/来源        备注
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
京东    ¥8,999     京东自营          ✅
淘宝    ¥8,780     某某数码          -
拼多多  ¥8,499     百亿补贴          🔥
抖音    ¥8,699     某某直播间        -
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📅 采集时间：<ISO>
💡 最低价：拼多多 ¥8,499
⚠️ 价格实时变动
```

### 7. 容错
| 问题 | 处理 |
|------|------|
| 京东验证码 | 等待 2s 重试，最多 2 次 |
| 淘宝登录弹窗 | 尝试关闭，失败则标记 |
| 拼多多 IP 限制 | 移动版降级，降低频率 |
| 抖音 JS 渲染 | 延长等待至 8s |
| 全部失败 | 返回错误摘要，不空输出 |

## 反爬策略
- 平台间随机间隔 3-5s
- viewport 微调 ±50px
- 不登录态搜索
- 同一平台 1 分钟内不重复搜

## 注意事项
- 完成后关闭 Playwright 页面
- 价格仅个人参考，不保证实时准确
- 持续触发验证的平台标记 🛡️ 跳过
