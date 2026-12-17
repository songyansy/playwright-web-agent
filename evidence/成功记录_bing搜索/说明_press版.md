# 成功记录（最终版）：Bing 搜索任务端到端跑通，press 提交

**日期**：2026-12-17
**项目**：浏览器自动化 Agent（Playwright）
**测试任务**：在搜索框输入 Playwright 并点击搜索，直到页面出现搜索结果（至少 5 条结果链接）
**结果**：3 步完成，判据满足

> 本版与 `说明.md`（上一版）的区别：第 2 步用 `press Enter` 提交，而不是直接构造搜索 URL。三步全是真实交互。

---

## 一、执行过程

终端输出（`01_终端输出_press版.png`）：

```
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

截图（`02_结果页截图_press版.png`）：Bing 搜索结果页，显示「293,000 条结果」，首条为 Playwright 中文网（nodejs.cn）。

---

## 二、为什么要从 open 改成 press

上一版第 2 步是 `open` 直接构造 `https://cn.bing.com/search?q=Playwright`。虽然能跑通，但有两个问题：

1. **不是真实交互**。用户不会这么做，Agent 也不该这么做
2. **不通用**。换到需要 POST 表单或 CSRF token 的站点，构造 URL 直接失效

改之前还遇到一次失败：模型在 Bing 首页找不到搜索按钮，输出 `fail`：

```
规划：{'action': 'fail', 'reason': '当前页面已输入 Playwright，但元素列表中没有可点击的搜索按钮或提交控件，无法在不编造 ref 的情况下触发搜索'}
```

**根因**：Bing 的搜索按钮是 `<label id="sb_form_go">`，Observer 只扫 `a / button / input / select / textarea / [role=button]`，抓不到 label；同时 execute 里没有 press 动作，两条提交路径都堵死。

**修复三处**：

- `main.py: execute()` 新增 `press` 分支，支持 `page.keyboard.press(key)`
- `planner.py: validate()` 放行 `press`
- `planner.py` SYSTEM 加规则 8：「在输入框填完内容后，如果要提交，直接用 press Enter，不要去找搜索按钮」

---

## 三、关键观察

### 1. 模型诚实报 fail 比假阳性好

对比百度那次（见 `../失败记录_百度验证拦截/`）：模型把验证码页当成"搜索后的正常跳转"，报 `done`。这次它明确说"找不到提交控件，无法在不编造 ref 的情况下触发搜索"，报 `fail`。

**假阳性比失败更危险。** 假阳性让上层误以为任务完成了，实际什么都没拿到；诚实 fail 至少暴露了能力缺口。

### 2. 能力缺口要靠补工具解决，不是靠改 prompt

第一次尝试只加 prompt 规则（"优先用 Enter 提交"），模型仍然 fail，因为它没有 press 这个动作可调。加了 execute 分支之后，一次就过。

**Agent 的失败分两类**：判据缺失（靠 prompt 补）和能力缺失（靠工具补）。分不清这两类，会一直在 prompt 里打转。

---

## 四、四段架构验证结果

| 模块 | 职责 | 本次表现 |
|---|---|---|
| 观察 observer | 扫描可交互元素、打 data-ref 标记、提取属性 | 37 个（首页）→ 70 个（结果页），可见性过滤生效 |
| 规划 planner | 根据任务+状态+元素+历史输出单步动作 | 3 步全部合理，第 2 步用 press 而非 open |
| 执行 executor | 按 ref 定位并执行 click/fill/press/open/scroll | 2 次操作全部成功，无超时 |
| 验证 verifier | 检查任务判据是否满足 | 隐含在 planner 的 done 判断中，第 3 步核对了结果链接存在 |

---

## 五、代码版本

`code_press/` 目录下是本次成功运行对应的三个文件：

- `planner.py`：SYSTEM 含规则 6（拦截识别）、规则 7（完成判据）、规则 8（press 提交）；`_extract_json` 兜底；`temperature=0`
- `observer.py`：元素清单含 `id`、`placeholder` 字段
- `main.py`：新增 `press` 分支；`--disable-blink-features=AutomationControlled`；`goto` 用 `domcontentloaded` + 1500ms 固定等待

**环境**：Python 3.12.10，venv，AGICTO 中转（base `https://api.agicto.cn/v1`，model `qwen3.8-flash`），Playwright + Chromium。

---

## 六、已知局限

1. 只在 Bing 验证过，未测需要登录态的站点
2. 未处理 iframe 内的元素（跨域 iframe 取不到）
3. `history` 无长度裁剪，长任务会撑大 prompt
4. 单步串行，无并行；这是刻意设计，为了每步可观测
5. 验证模块尚未独立成模块，判据靠任务描述提供
6. Observer 抓不到 `label` 类提交控件，靠 press Enter 绕过；换到只能用按钮提交的站点仍会卡住
