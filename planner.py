import json, os, re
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
6. 如果当前页面是验证码、安全验证、登录页、错误页，action=fail，reason 写"被拦截：<具体情况>"
7. 只有任务描述里的成功判据真正满足了，才能输出 done；判据不满足时不能输出 done
8. 在输入框填完内容后，如果要提交，直接用 {"action": "press", "key": "Enter"}，不要去找搜索按钮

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
{{"action": "open|click|fill|select|scroll|press|done|fail", "ref": "@eN", "value": "...", "key": "...", "reason": "..."}}"""

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    u = resp.usage
    print(f"  tokens: prompt={u.prompt_tokens} completion={u.completion_tokens} total={u.total_tokens}")
    return _extract_json(resp.choices[0].message.content)


def _extract_json(text: str) -> dict:
    """兜住 markdown 代码块和前后废话"""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"模型输出不含 JSON: {text[:200]}")
    return json.loads(text[start:end + 1])


def validate(action: dict, elements: list[dict]) -> bool:
    if action["action"] in ("open", "scroll", "press", "done", "fail"):
        return True
    return action.get("ref") in {e["ref"] for e in elements}