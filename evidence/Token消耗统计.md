# Token 消耗统计：Bing 搜索任务（press 版）

**日期**：2026-12-17
**模型**：qwen3.8-flash（AGICTO 中转，base `https://api.agicto.cn/v1`）
**任务**：在搜索框输入 Playwright 并点击搜索，直到页面出现搜索结果（至少 5 条结果链接）
**数据来源**：`planner.py` 里 `resp.usage`（OpenAI SDK 返回的 usage 字段）

## 统计表

| 步骤 | 动作 | prompt_tokens | completion_tokens | total_tokens |
| --- | --- | --- | --- | --- |
| 第 1 步 | fill 输入 Playwright | 1280 | 130 | 1410 |
| 第 2 步 | press Enter | 1320 | 204 | 1524 |
| 第 3 步 | done | 1985 | 217 | 2202 |
| **合计** | | **4585** | **551** | **5136** |

## 说明

- 第 1 步 1280：SYSTEM prompt + 任务 + 37 个元素清单
- 第 2 步 1320（+40）：多了第 1 步 history 一条
- 第 3 步 1985（+665）：多了第 2 步 history，且元素从 37 涨到 70（结果页）
- 全程 3 步合计 5136 tokens

## 两个结论

1. **prompt 是大头**：4585 / 5136 ≈ 89%，completion 只占 11%。这个 Agent 的成本主要在"每步重发全量上下文"，不在模型生成
2. **prompt 会滚雪球**：3 步涨了 55%（1280 → 1985）。每多一步 history 多一条、页面元素可能翻倍。跑到 8–10 步会明显撑大 —— README「已知局限」里 history 无裁剪那条，数据就来自这里
