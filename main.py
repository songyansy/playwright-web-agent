import sys
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

from planner import plan, validate
from observer import observe, page_state, ref_locator

MAX_STEPS = 10


def execute(page, action):
    """执行单个动作，返回 (是否成功, 错误信息)"""
    act = action["action"]
    try:
        if act == "open":
            page.goto(action["value"], wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)
        elif act == "click":
            ref_locator(page, action["ref"]).click(timeout=5000)
        elif act == "fill":
            ref_locator(page, action["ref"]).fill(action.get("value", ""), timeout=5000)
        elif act == "select":
            ref_locator(page, action["ref"]).select_option(action.get("value", ""), timeout=5000)
        elif act == "scroll":
            page.mouse.wheel(0, 600)
        elif act == "press":
            key = action.get("key", "Enter")
            if action.get("ref"):
                ref_locator(page, action["ref"]).press(key, timeout=5000)
            else:
                page.keyboard.press(key)
        else:
            return False, f"未知动作 {act}"
        page.wait_for_timeout(800)
        return True, ""
    except PWTimeout as e:
        return False, f"超时 {e}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def run(task: str, url: str, headless: bool = False, max_steps: int = MAX_STEPS):
    history = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            record_video_dir="videos/",
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        # page = browser.new_page()
        page.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(1500)

        for i in range(1, max_steps + 1):
            state = page_state(page)
            elements = observe(page)
            print(f"\n── 第 {i} 步 ──")
            print(f"页面：{state['title']} | {state['url']}")
            print(f"元素：{len(elements)} 个")

            action = plan(task, state, elements, history)
            print(f"规划：{action}")

            if action["action"] == "done":
                print("\n✅ 任务完成")
                break
            if action["action"] == "fail":
                print(f"\n❌ 无法继续：{action.get('reason')}")
                break
            if not validate(action, elements):
                print(f"⚠️ ref {action.get('ref')} 不存在，跳过")
                history.append({**action, "error": "invalid ref"})
                continue

            ok, err = execute(page, action)
            print(f"执行：{'成功' if ok else '失败 — ' + err}")
            history.append({**action, "result": "ok" if ok else err})
        else:
            print(f"\n⚠️ 达到 {max_steps} 步上限，强制结束")

        page.screenshot(path="final.png")
        print("截图已存 final.png")
        context.close()  
        browser.close()


if __name__ == "__main__":
    run(
        task="在搜索框输入 Playwright 并点击搜索，直到页面出现搜索结果（至少 5 条结果链接）",
        url="https://cn.bing.com",
        headless=False,
    )