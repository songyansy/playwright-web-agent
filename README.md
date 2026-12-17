# 浏览器自动化 Agent（Playwright）

一个自己写的网页操作 Agent：给它一句自然语言任务，它自己看页面、决定下一步、执行、再看，直到任务完成。

不是录脚本。每一步都是模型根据当前页面重新判断的，页面变了它能跟着变。

## 能做什么

```bash
python main.py
# 任务：在搜索框输入 Playwright 并点击搜索，直到页面出现搜索结果（至少 5 条结果链接）
```

实际跑通记录（2026-12-17，Bing）：

```plaintext
── 第 1 步 ──
页面：搜索 - Microsoft 必应 | https://cn.bing.com/
元素：37 个
规划：{'action': 'fill', 'ref': '@e11', 'value': 'Playwright', 'reason': '在搜索框输入关键词 Playwright'}
执行：成功

── 第 2 步 ──
页面：搜索 - Microsoft 必应 | https://cn.bing.com/
元素：37 个
规划：{'action': 'press', 'key': 'Enter', 'reason': '提交搜索关键词 Playwright'}
执行：成功

── 第 3 步 ──
页面：Playwright - 搜索 | https://cn.bing.com/search?q=Playwright
元素：70 个
规划：{'action': 'done', 'reason': '页面已出现至少 5 条 Playwright 搜索结果链接'}
```

三步全是真实交互：填框 → 按回车 → 确认结果。没有构造 URL 抄近路。

截图见 `evidence/成功记录_bing搜索/`。

## 架构

四段 + 一个回环：

```plaintext
                    ┌──────────────────────────────┐
                    │                              │
                    ▼                              │
              ┌──────────┐   action   ┌──────────┐ │
   任务 ─────▶│ Planner  │───────────▶│ Executor │─┴──▶ 页面变化
   状态 ─────▶│  规划    │            │  执行    │
   元素 ─────▶└──────────┘            └──────────┘
                    ▲                              │
                    │                              │
                    └──── history ◀── Observer ◀───┘
                                        观察
```

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 观察 | `observer.py` | 扫描可交互元素，打 data-ref 标记，提取 id/text/placeholder/name/href |
| 规划 | `planner.py` | 输入任务 + 页面状态 + 元素清单 + 执行历史，输出单个动作 |
| 执行 | `main.py: execute()` | 按 ref 定位，执行 click / fill / select / scroll / press / open |
| 验证 | `main.py: run()` + 任务描述 | 判据由任务描述给出，模型对照当前页面判断是否满足 |

关键：每步都重新观察、重新规划。不是一次性把全程拆完——那样第 2 步就会失效。

## 快速开始

### 1. 装依赖

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium
```

`playwright install chromium` 要单独跑，它会下载约 300MB 的浏览器内核，`pip` 不管这一步。

### 2. 配环境变量

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

打开 `.env`，把 `AGICTO_API_KEY` 换成真实的 key。`.env` 已在 `.gitignore` 里，不会进仓库。

### 3. 运行

```bash
python main.py
```

跑完会在根目录生成 `final.png`，是最后一步的页面截图。

## 五个设计决策

### 1. 一次只规划一个动作

页面是动态的。一次规划全程，第 2 步之后必然失效——因为你不知道点完会变成什么样。

这一步决定了它是 Agent 而不是脚本。

### 2. 用 data-ref 属性，不用数组下标

如果说"点第 5 个按钮"，页面插进一条广告，第 5 个就变成别的了。

data-ref 直接绑在 DOM 节点上，执行时用 `page.locator('[data-ref="@e3"]')` 精确找回。

### 3. 可见性过滤 + 元素上限 80

隐藏元素点了会报错或无反应。不过滤的话，模型可能规划出"点击 @e17"，而 @e17 是 display:none 的下拉项，直接卡死。

一个电商首页有 300+ 可交互元素。全塞进去 token 爆掉，而且噪音太多模型反而选错。

### 4. 完成判据必须写进任务描述

对比两次运行：

| 任务描述 | 结果 |
| --- | --- |
| "在百度搜索框输入 Playwright 并点击搜索" | 点完跳验证码页，模型报 done，理由是"属于搜索后的正常跳转" |
| "…直到页面出现搜索结果（至少 5 条结果链接）" | 模型核对元素数量和结果存在，才报 done |

Agent 的"成功"必须由可验证的外部条件定义，不能交给模型自己判断。

### 5. goto 用 domcontentloaded 不用 networkidle

百度首页有推荐流轮询，networkidle 永远等不到，30 秒超时。改成 domcontentloaded + 1500ms 固定等待。

## 已知局限

- 只在 Bing 验证过，没测需要登录态的站点
- 不处理 iframe 内元素（跨域取不到）
- history 无长度裁剪，长任务会撑大 prompt
- 单步串行、无并行——刻意设计，为了每步可观测
- 验证没独立成模块，判据靠任务描述提供，模型仍可能钻空子
- 模型早期会"抄近路"（直接构造搜索 URL 跳过点击），加 press 动作 + prompt 规则后已缓解，换站点仍可能出现
- Observer 只扫 `a / button / input / select / textarea / [role=button]`，`label` 类提交控件抓不到，靠 press Enter 绕过

## 目录

```plaintext
浏览器Agent项目/
├── main.py                     执行 + 验证 + 主循环
├── observer.py                 观察模块
├── planner.py                  规划模块
├── requirements.txt            依赖清单
├── .env.example                配置模板（复制成 .env 填 key）
├── .gitignore
├── README.md
└── evidence/
    ├── 成功记录_bing搜索/
    │   ├── 说明_press版.md        最终版：press 提交，三步真实交互
    │   ├── 说明.md                上一版：open 构造 URL，保留作对照
    │   ├── 01_终端输出_press版.png
    │   ├── 02_结果页截图_press版.png
    │   ├── code_press/            最终版代码
    │   └── code/                  上一版代码
    └── 失败记录_百度验证拦截/
        ├── 说明.md                假阳性完整链路：现象→根因→修复→验证
        ├── 01_终端输出.png
        ├── 02_验证页截图.png
        └── code/
```

## 证据

### 最终版：press 提交

`evidence/成功记录_bing搜索/说明_press版.md`

三步全是真实交互：填框 → 按回车 → 确认结果。第 2 步用 `press Enter`，不是构造 URL。文中记录了从 `open` 改成 `press` 的完整过程：模型先报 `fail`（找不到提交按钮），补上 press 动作后才通过。

### 上一版：open 构造 URL

`evidence/成功记录_bing搜索/说明.md`

第 2 步直接构造 `https://cn.bing.com/search?q=Playwright` 跳到结果页。能跑通，但不是真实交互，换站点就失效。

**保留这一版是为了对照**：同一个任务、同一个页面，模型先后给出了 `open`（抄近路）和 `fail`（找不到工具）两种反应。前者说明它会自己找捷径，后者说明它的能力边界在哪。

### 失败记录：百度验证拦截

`evidence/失败记录_百度验证拦截/说明.md`

跳到验证码页，元素 0 个，模型报 `done`，理由是"属于搜索后的正常跳转"。假阳性的两层根因和 7 项修复对照表都在里面。

---

失败那条比成功那条更值得看。任务实际失败但 Agent 报告成功，这是 Agent 类项目最常见的坑。


### 状态图与 Token 统计

- `evidence/agent_loop_flow.html`：Agent 主循环状态图（观察 → 规划 → 判 done/fail → 校验 ref → 执行 → 回观察，外圈 MAX_STEPS=10）
- `evidence/Token消耗统计.md`：3 步共 5136 tokens，prompt 占 89%，第 3 步比第 1 步涨 55%