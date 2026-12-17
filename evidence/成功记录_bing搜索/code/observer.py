from playwright.sync_api import Page

INTERACTIVE_SELECTOR = (
    "a[href], button, input, select, textarea, "
    "[role='button'], [role='link'], [role='checkbox'], [role='tab'], "
    "[onclick], [contenteditable='true']"
)

MAX_ELEMENTS = 80
MAX_TEXT = 60


def observe(page: Page, max_elements: int = MAX_ELEMENTS) -> list[dict]:
    """扫描可交互元素，打 data-ref 标记，返回清单"""
    return page.evaluate(
        """
        ({selector, maxText, maxElements}) => {
            document.querySelectorAll('[data-ref]').forEach(el =>
                el.removeAttribute('data-ref'));

            const out = [];
            let idx = 0;

            for (const el of document.querySelectorAll(selector)) {
                if (idx >= maxElements) break;

                const rect = el.getBoundingClientRect();
                const style = getComputedStyle(el);
                if (rect.width === 0 || rect.height === 0) continue;
                if (style.display === 'none') continue;
                if (style.visibility === 'hidden') continue;
                if (parseFloat(style.opacity) === 0) continue;

                const ref = `@e${++idx}`;
                el.setAttribute('data-ref', ref);

                let text = (el.innerText || el.textContent || '').trim();
                if (!text) text = el.getAttribute('placeholder') || '';
                if (!text) text = el.getAttribute('aria-label') || '';
                if (!text) text = el.getAttribute('title') || '';
                if (!text && el.tagName === 'INPUT') text = el.value || '';

                out.push({
                    ref,
                    tag: el.tagName.toLowerCase(),
                    type: el.getAttribute('type') || '',
                    id: el.id || '',
                    text: text.replace(/\\s+/g, ' ').slice(0, maxText),
                    name: el.getAttribute('name') || '',
                    placeholder: el.getAttribute('placeholder') || '',
                    href: (el.getAttribute('href') || '').slice(0, 100),
                    disabled: el.disabled || false,
                });
            }
            return out;
        }
        """,
        {"selector": INTERACTIVE_SELECTOR, "maxText": MAX_TEXT, "maxElements": max_elements},
    )


def page_state(page: Page) -> dict:
    return {"url": page.url, "title": page.title()}


def ref_locator(page: Page, ref: str):
    """执行模块用：按 ref 找回元素"""
    return page.locator(f'[data-ref="{ref}"]')
