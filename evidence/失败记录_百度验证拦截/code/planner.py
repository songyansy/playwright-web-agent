import json, os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).with_name(".env"))

MODEL = os.getenv("AGICTO_CHAT_MODEL", "qwen3.8-flash")

client = OpenAI(
    api_key=os.getenv("AGICTO_API_KEY"),
    base_url=os.getenv("AGICTO_BASE_URL", "https://api.agicto.cn/v1"),
)

SYSTEM = """你是网页操作规划器。根据任务、已执行步骤、当前页面元素，输出下一步动作。

规则：
1. 一次只输出一个动作，不要规划全程
2. ref 必须来自当前元素列表，禁止编造
3. 任务已完成 → action=done
4. 无法继续 → action=fail，reason 写清卡在哪
5. 不要重复已执行过的操作

只输出 JSON。"""


def plan(task: str, state: dict, elements: list[dict], history: list[dict]) -> dict:
    user = f"""任务：{task}

当前页面：
标题：{state['title']}
URL：{state['url']}

已执行步骤：
{json.dumps(history, ensure_ascii=False, indent=2) if history else "（无）"}

当前页面元素：
{json.dumps(elements, ensure_ascii=False, indent=2)}

输出下一步动作 JSON：
{{"action": "open|click|fill|select|scroll|done|fail", "ref": "@eN", "value": "...", "reason": "..."}}"""

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(resp.choices[0].message.content)


def validate(action: dict, elements: list[dict]) -> bool:
    if action["action"] in ("open", "scroll", "done", "fail"):
        return True
    return action.get("ref") in {e["ref"] for e in elements}