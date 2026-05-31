# 泉水生活 DApp 设计系统

> **版本**: v1.0 | **基于**: 泉水生活 DApp 完整技术文档 v8.0 + 前端原型 v1.0 + MCP 服务器 v1.0
> **生成日期**: 2026-05-31

---

## 1. Visual Theme & Atmosphere（视觉主题与氛围）

### 品牌设计哲学

"**泉水生活**" 品牌融合三大核心理念：

| 理念 | 解读 | 视觉表达 |
|------|------|---------|
| **纯净如水** | 透明、安全、可信赖的金融生活平台 | 大面积留白、极简布局、柔和光影 |
| **轻奢质感** | 不张扬的高级感、细节处的精致 | 薄荷青 + 香槟金配色、大圆角卡片、微阴影 |
| **生活服务** | 从喝水到商旅、从娱乐到理财的一站式体验 | 移动端优先、底部Tab导航、信息层级清晰 |

### 视觉基调

移动端优先的 **浅色轻奢** 风格。白底黑字确保阅读舒适度，薄荷青传递水的纯净，香槟金点缀轻奢质感。

### 核心视觉特征

- `清新` `轻奢` `柔和` `移动优先` `信息层级清晰`

### 光影与质感

极轻极柔的阴影体系（`rgba(0,0,0,0.03)~rgba(0,0,0,0.06)`），白色卡片在灰白背景上自然浮起，不抢夺内容注意力。大圆角（20px）营造柔和亲近感。

---

## 2. Color Palette & Roles（调色板与角色）

所有颜色唯一定义在 `:root`，前端 HTML、MCP 客户端图标、后端管理界面均引用同一套变量。

### Brand & Primary Colors

| CSS 变量名 | HEX | 色值 | 用途 |
|-----------|-----|--------------|------|
| `--color-primary` | `#6BA3A3` | 薄荷青 | 主品牌色、按钮、链接、活跃态 |
| `--color-primary-light` | `#E8F4F4` | 浅薄荷 | 背景色块、Tag底色 |
| `--color-gold` | `#C9A96E` | 香槟金 | 点缀色、VIP标识、赔率高亮 |
| `--color-gold-light` | `#F7F3EC` | 浅金色 | 金色底色块 |

### Neutral / Gray Scale

| CSS 变量名 | HEX | 色值 | 用途 |
|-----------|-----|------|------|
| `--color-bg-page` | `#F8F9FA` | 极浅灰白 | 页面背景 |
| `--color-bg-card` | `#FFFFFF` | 纯白 | 卡片、弹窗、输入框背景 |
| `--color-text-primary` | `#1A1A1A` | 近黑 | 正文标题、主要内容 |
| `--color-text-secondary` | `#7A7A7A` | 中灰 | 次要文字、辅助信息 |
| `--color-text-tertiary` | `#A8A8A8` | 浅灰 | 占位符、禁用文字 |
| `--color-border` | `#EFEFEF` | 极浅灰 | 卡片边框 |
| `--color-divider` | `#F0F0F0` | 分割线 | 区块分割线 |

### Semantic Colors

| CSS 变量名 | HEX | 色值 | 用途 |
|-----------|-----|------|------|
| `--color-success` | `#7CB98B` | 柔绿 | 成功、已签到、盈利 |
| `--color-warning` | `#D4A843` | 暖金 | 警告、待处理 |
| `--color-error` | `#D46B6B` | 柔红 | 错误、失败、亏损 |

---

## 3. Typography Rules（排版规则）

### Font Family

```
font-family: 'Inter', 'PingFang SC', 'Microsoft YaHei', sans-serif;
```

Inter 为英文数字主字体（开源、现代），PingFang SC / Microsoft YaHei 为中文字体回退。

### Type Scale

| 层级 | Font Size | Font Weight | Line Height | 使用场景 |
|------|-----------|-------------|-------------|---------|
| Display Hero | 28px | 700 Bold | 1.3 | 首页Banner标题 |
| Heading 1 | 22px | 600 SemiBold | 1.4 | 页面大标题 |
| Heading 2 | 18px | 600 SemiBold | 1.4 | 模块标题 |
| Heading 3 | 16px | 600 SemiBold | 1.5 | 卡片标题 |
| Body | 14px | 400 Regular | 1.6 | 正文内容 |
| Body Small | 13px | 400 Regular | 1.5 | 次要内容 |
| Caption | 12px | 400 Regular | 1.5 | 标签、辅助文字 |
| Nano | 11px | 400 Regular | 1.4 | 角标、最小标签 |

### 设计哲学

所有字号相对较小（最大28px），因为移动端屏幕有限，需在有限空间展示更多信息。字重层级清晰：600 用于标题，400 用于正文，不额外增加 500/300 等冗余字重。

---

## 4. Component Stylings（组件样式）

### Buttons

| 变体 | 背景 | 文字色 | 边框 | 圆角 | Padding | Hover | Active |
|------|------|--------|------|------|---------|-------|--------|
| Primary | `--color-primary` (#6BA3A3) | `#FFFFFF` | 无 | 14px | 12px 24px | opacity 0.9 | opacity 0.8 |
| Secondary | 透明 | `--color-primary` | 1.5px solid #6BA3A3 | 14px | 12px 24px | bg #E8F4F4 | bg #D0E8E8 |
| Gold | `--color-gold` (#C9A96E) | `#FFFFFF` | 无 | 14px | 12px 24px | opacity 0.9 | opacity 0.8 |
| Ghost | 透明 | `--color-text-secondary` | 无 | 14px | 12px 24px | bg #F5F5F5 | bg #EFEFEF |
| Danger | `--color-error` (#D46B6B) | `#FFFFFF` | 无 | 14px | 12px 24px | opacity 0.9 | opacity 0.8 |

### Cards

| 属性 | 值 |
|------|-----|
| Background | `--color-bg-card` (#FFFFFF) |
| Border | none (或 `--color-border` 1px when needed) |
| Border Radius | `--radius-card` (20px) |
| Box Shadow | `--shadow-sm` (0 2px 8px rgba(0,0,0,0.04)) |
| Padding | 16px |
| Margin Bottom | 12px |

### Inputs

| 属性 | 值 |
|------|-----|
| Background | `#FFFFFF` |
| Text Color | `--color-text-primary` (#1A1A1A) |
| Placeholder | `--color-text-tertiary` (#A8A8A8) |
| Border | 1.5px solid `--color-border` (#EFEFEF) |
| Border Radius | `--radius-input` (10px) |
| Padding | 12px 16px |
| Focus | border-color `--color-primary`; box-shadow 0 0 0 2px rgba(107,163,163,0.15) |
| Error State | border-color `--color-error` |

### Navigation (Bottom Tab Bar)

| 属性 | 值 |
|------|-----|
| Background | `#FFFFFF` |
| Active Color | `--color-primary` (#6BA3A3) |
| Inactive Color | `--color-text-tertiary` (#A8A8A8) |
| Height | 56px |
| Border Top | 1px solid `--color-divider` |
| Icon Size | 24px |
| Label Size | 11px |

### Badges / Tags

| 属性 | 值 |
|------|-----|
| Background | `--color-primary-light` (#E8F4F4) |
| Text Color | `--color-primary` (#6BA3A3) |
| Border Radius | `--radius-tag` (6px) |
| Padding | 2px 8px |
| Font Size | 12px |

### Modals / Dialogs

| 属性 | 值 |
|------|-----|
| Overlay Background | rgba(0,0,0,0.4) |
| Content Background | `#FFFFFF` |
| Border Radius | 20px |
| Box Shadow | 0 8px 32px rgba(0,0,0,0.06) |
| Padding | 24px |
| Animation | fadeIn 0.3s ease-in-out |

---

## 5. Layout Principles（布局原则）

### 布局定位

移动端优先（设计基准宽度 375px），最大宽度 430px，居中显示。桌面端保留两侧留白。

### Spacing System

基数 `4px`。

| Token | 值 | 用途 |
|-------|-----|------|
| `--space-4` | 16px | 卡片内边距 |
| `--space-5` | 24px | 区块间距 |
| `--space-6` | 32px | 大区块间距 |
| `--space-8` | 40px | 页面分区间距 |
| `--space-10` | 48px | 标题与内容间距 |
| `--space-12` | 56px | 底部安全区 |

### Container

设计宽度: 430px（移动端），居中，左右各 16px padding。桌面端 max-width: 430px + 自动居中。

### 留白哲学

"**如水的呼吸感**"——不堆砌信息，每个区块间保留充足间距（32px~40px），让用户在滑动中自然获取信息，不被视觉噪音干扰。

---

## 6. Depth & Elevation（深度与层级）

### Shadow System

| 层级 | Box Shadow | 用途 |
|------|-----------|------|
| shadow-xs | `0 1px 3px rgba(0,0,0,0.03)` | 极浅层，小控件 |
| shadow-sm | `0 2px 8px rgba(0,0,0,0.04)` | 卡片默认阴影 |
| shadow-md | `0 4px 16px rgba(0,0,0,0.05)` | 浮层卡片 |
| shadow-lg | `0 8px 32px rgba(0,0,0,0.06)` | Modal/Dialog |

### Surface Layers

| 层级 | z-index | 背景色 | 用途 |
|------|---------|--------|------|
| Background | 0 | `--color-bg-page` | 页面底层 |
| Surface | 1 | `--color-bg-card` | 普通卡片 |
| Elevated | 10 | `#FFFFFF` | 浮层卡片、下拉菜单 |
| Overlay | 100 | `#FFFFFF` | Modal、Dialog |
| Toast | 1000 | `#1A1A1A` | Toast 提示 |

### Z-index Scale

| 元素 | z-index |
|------|---------|
| 页面内容 | 0 |
| 卡片 | 1 |
| 底部Tab导航 | 100 |
| 固定Header | 200 |
| Modal 遮罩 | 500 |
| Modal 内容 | 510 |
| Toast | 1000 |

---

## 7. Do's and Don'ts（设计规范与禁忌）

### Do's（推荐实践）

1. **保持大面积留白**：每个区块上下间距不少于 24px，让内容呼吸
2. **薄荷青做主色调**：按钮、链接、选中态、图标主色统一使用 `#6BA3A3`
3. **香槟金用于点缀**：仅用于VIP标识、赔率高亮、金币图标，占总面积 <5%
4. **白底黑字保证可读性**：输入框、卡片内容区始终白底 `#FFFFFF` 黑字 `#1A1A1A`
5. **大圆角柔和边界**：卡片 20px，按钮 14px，输入框 10px
6. **移动端优先设计**：所有页面最大宽度 430px，底部Tab导航
7. **信息扁平化**：不超过3层信息层级，避免嵌套过深
8. **语义色统一**：成功用柔绿 `#7CB98B`，错误用柔红 `#D46B6B`

### Don'ts（禁止做法）

1. **不要使用深色模式**：所有页面保持浅色主题，不引入深色背景
2. **不要使用高饱和颜色**：禁用 #FF0000、#00FF00 等纯色，所有颜色柔和处理
3. **不要堆砌信息**：首页不超过4个内容区块，每个区块不超过6个条目
4. **不要使用小圆角**：禁止 `border-radius: 4px`，最小圆角 6px
5. **不要引入额外字体权重**：仅使用 400 Regular 和 600 SemiBold
6. **不要在大面积区域使用金色**：金色仅用于点缀，不可用于页面背景或大区块
7. **不要使用侧边栏导航**：移动端始终使用底部Tab导航
8. **不要在卡片中使用强阴影**：阴影通透（opacity 0.03~0.06），不产生沉重感

---

## 8. Responsive Behavior（响应式行为）

### Device Strategy

**移动端优先（Primary）**：设计基准 375px，优化范围 320px~430px。桌面端保留同布局，居中显示。

| 断点 | 宽度 | 布局行为 |
|------|------|---------|
| Mobile S | 320px~374px | 内容自适应缩小，2列变1列 |
| Mobile M | 375px~430px | 设计基准，完整布局 |
| Tablet | 431px~768px | 居中 430px 容器，背景延展 |
| Desktop | >768px | 居中 430px 容器，保留两侧留白 |

### Touch Targets

所有可点击元素最小触摸目标 `44px`。图标按钮增加 padding 确保达标。

### Font Scaling

移动端固定像素值（px），不随设备宽度缩放。确保文字在 320px~430px 范围内稳定可读。

---

## 9. Agent Prompt Guide（AI 代理提示指南）

### Quick Reference

```
项目: 泉水生活 DApp
技术栈: React 18 + Vite + Tailwind CSS（前端）
        Python 3.11 + FastAPI + SQLAlchemy 2.0 + Celery（后端）
        MySQL 8.0 + Redis 7.0（数据）
        FastMCP 3.3（智能服务）
部署: 腾讯云 Lighthouse（重庆）, Nginx, PM2
域名: https://ws.hi.cn
MCP端点: https://ws.hi.cn/mcp/sse
设计风格: 浅色轻奢 · 移动端优先 · 薄荷青(#6BA3A3) + 香槟金(#C9A96E)
核心变量:
  --color-primary: #6BA3A3
  --color-gold: #C9A96E
  --color-bg-page: #F8F9FA
  --color-bg-card: #FFFFFF
  --color-text-primary: #1A1A1A
  --radius-card: 20px
  --radius-button: 14px
```

### Component Prompts

**生成登录页：**
> 使用泉水生活设计系统，创建一个移动端登录页面，包含薄荷青品牌色(#6BA3A3)的登录按钮、白底黑字的输入框、底部有「忘记密码」链接，页面背景#F8F9FA，白色卡片圆角20px，底部Tab导航包含「首页/商城/游戏/我的」

**生成卡片组件：**
> 创建一个信息卡片组件，白底(#FFFFFF)、圆角20px、阴影0 2px 8px rgba(0,0,0,0.04)、内边距16px、标题用18px #1A1A1A SemiBold、正文用14px #7A7A7A Regular

**生成资产展示组件：**
> 创建一个5项资产（模拟豆/SIM、游戏豆/GAME、泉晶/QUAN、水滴/DROP、余额/BAL）的水平展示卡片，每项图标+名称+数值，浅薄荷背景色#E8F4F4

**生成导航栏：**
> 创建一个移动端底部Tab导航栏，5个Tab（首页/商城/游戏/MCN/我的），选中态薄荷青#6BA3A3，未选中态#A8A8A8，高度56px，白色背景+顶部1px分割线

**生成MCP连接器组件：**
> 创建一个MCP服务状态指示器，显示已连接的16个tools（美团商旅5、币安行情4、世界杯赛事4、MCN自媒体3），连接状态用柔绿#7CB98B，断开用柔红#D46B6B

### Iteration Guide

1. **保持品牌一致性**：所有新页面/组件首次生成时，先检查是否遵循 `--color-primary` 和 `--color-gold` 品牌色
2. **移动端优先**：所有UI设计从 375px 宽度开始，确保核心功能在 320px 可用
3. **白底黑字优先**：输入框、表格、卡片内容区默认白底黑字，除非特殊设计需求
4. **MCP 数据实时性**：行情价格通过 MCP `binance_get_ticker` 获取，缓存延迟不超过2秒
5. **错误处理**：MCP 调用失败时显示友好的空状态，不暴露原始错误信息
6. **分页规范**：列表类数据统一使用 10 条/页，底部加载更多
7. **反馈确认**：关键操作（下单、支付、签到）需有明确的成功/失败反馈
8. **内存缓存优先**：MCP 调用结果前端缓存 30 秒，减少重复请求
9. **图表采用轻量方案**：K线/走势图使用 SVG 内联实现，不引入重量的图表库
10. **API 路径一致性**：前端 API 调用统一走 `/api/*` Nginx 代理，MCP 调用走 `mcpClient.callTool()`

---

## 附录：MCP 智能服务工具清单

当前 MCP 服务器 (FastMCP 3.3 at `https://ws.hi.cn/mcp/sse`) 已注册 **16 个 tools**：

### 美团商旅模块（5 tools）
| Tool | 功能 | 数据来源 |
|------|------|---------|
| `meituan_search_hotels` | 搜索酒店：城市、日期、关键词 | 美团开放API / 模拟 |
| `meituan_get_hotel_detail` | 酒店详情：房型、设施、评价 | 美团开放API / 模拟 |
| `meituan_search_food` | 搜索餐饮门店 | 美团开放API / 模拟 |
| `meituan_search_flights` | 搜索航班：出发/到达/日期 | 美团开放API / 模拟 |
| `meituan_search_trains` | 搜索火车票：出发/到达/日期 | 美团开放API / 模拟 |

### 币安行情模块（4 tools）
| Tool | 功能 | 数据来源 |
|------|------|---------|
| `binance_get_ticker` | 实时价格（毫秒级缓存） | OKX优先 / Binance回退 |
| `binance_get_kline` | K线数据（1m/5m/15m/1h/4h/1d） | OKX API |
| `binance_get_orderbook` | 订单簿深度 | OKX API |
| `binance_get_exchange_info` | 主流币种行情概览 | OKX聚合 |

### 世界杯赛事模块（4 tools）
| Tool | 功能 | 数据来源 |
|------|------|---------|
| `worldcup_get_matches` | 世界杯赛程 | 模拟 / The Odds API |
| `worldcup_get_odds` | 比赛赔率 | 模拟 / The Odds API |
| `worldcup_get_standings` | 小组积分榜 | 内置数据 |
| `worldcup_get_teams` | 参赛球队列表 | 内置数据 |

### MCN自媒体模块（3 tools）
| Tool | 功能 | 数据来源 |
|------|------|---------|
| `social_get_hot_topics` | 热搜话题榜 | 微博API / 模拟 |
| `social_search_content` | 多平台内容搜索 | 模拟（各平台待接入） |
| `social_get_platform_list` | 平台列表及接入说明 | 内置 |

> 💡 所有 MCP tools 可通过 MCP 客户端连接 `https://ws.hi.cn/mcp/sse` 后调用。API 密钥配置在服务端 `/opt/quanshui-mcp/.env`。
