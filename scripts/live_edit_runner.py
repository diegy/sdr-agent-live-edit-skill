#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page, async_playwright

from browser_utils import connect_or_launch, expand_path


def load_config(config_path: str) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_dir(path_value: str) -> Path:
    output_dir = Path(path_value)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def build_output_dir(base_dir: Optional[str]) -> Path:
    root = Path(base_dir or "./tmp/runs")
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return ensure_dir(str(root / timestamp))


async def locator_target_kind(page: Page, selector: str) -> str:
    locator = page.locator(selector).first
    await locator.wait_for(state="visible")
    return await locator.evaluate(
        """
        (element) => {
          if (!element) return "missing";
          const tag = (element.tagName || "").toLowerCase();
          if (tag === "textarea") return "input";
          if (tag === "input") return "input";
          if (element.isContentEditable) return "contenteditable";
          return "text";
        }
        """
    )


async def read_locator_content(page: Page, selector: str, target: str = "auto") -> str:
    locator = page.locator(selector).first
    await locator.wait_for(state="visible")
    kind = target if target != "auto" else await locator_target_kind(page, selector)
    if kind == "input":
        return await locator.input_value()
    if kind == "html":
        return await locator.evaluate("(element) => element.innerHTML || ''")
    return await locator.evaluate("(element) => element.textContent || ''")


async def write_locator_content(page: Page, selector: str, value: str, target: str = "auto") -> None:
    locator = page.locator(selector).first
    await locator.wait_for(state="visible")
    kind = target if target != "auto" else await locator_target_kind(page, selector)
    if kind == "input":
        await locator.fill(value)
        return
    if kind == "contenteditable":
        await locator.evaluate(
            """
            (element, nextValue) => {
              element.focus();
              element.textContent = nextValue;
              element.dispatchEvent(new Event("input", { bubbles: true }));
              element.dispatchEvent(new Event("change", { bubbles: true }));
            }
            """,
            value,
        )
        return
    await locator.evaluate(
        """
        (element, nextValue) => {
          element.textContent = nextValue;
          element.dispatchEvent(new Event("input", { bubbles: true }));
          element.dispatchEvent(new Event("change", { bubbles: true }));
        }
        """,
        value,
    )


async def run_step(page: Page, step: Dict[str, Any], output_dir: Path, summary: Dict[str, Any]) -> None:
    action = step.get("action")
    if not action:
        raise ValueError(f"Step missing action: {step}")

    if action == "goto":
        await page.goto(step["url"], wait_until=step.get("wait_until", "domcontentloaded"))
        return

    if action == "wait_for":
        locator = page.locator(step["selector"]).first
        await locator.wait_for(
            state=step.get("state", "visible"),
            timeout=int(step.get("timeout_ms", 30000)),
        )
        return

    if action == "snapshot":
        name = step.get("name", "snapshot")
        image_path = output_dir / f"{name}.png"
        await page.screenshot(path=str(image_path), full_page=bool(step.get("full_page", True)))
        summary.setdefault("artifacts", []).append(str(image_path))
        if step.get("selector"):
            text_path = output_dir / f"{name}.txt"
            content = await read_locator_content(page, step["selector"], step.get("target", "auto"))
            text_path.write_text(content, encoding="utf-8")
            summary.setdefault("artifacts", []).append(str(text_path))
        return

    if action == "export_text":
        name = step.get("name", "export")
        output_path = output_dir / f"{name}.txt"
        content = await read_locator_content(page, step["selector"], step.get("target", "auto"))
        output_path.write_text(content, encoding="utf-8")
        summary.setdefault("artifacts", []).append(str(output_path))
        return

    if action == "fill":
        await write_locator_content(page, step["selector"], step.get("value", ""), step.get("target", "auto"))
        return

    if action == "replace_text":
        selector = step["selector"]
        target = step.get("target", "auto")
        current = await read_locator_content(page, selector, target)
        find_value = step.get("find")
        replace_value = step.get("replace")
        if find_value is None or replace_value is None:
            raise ValueError("replace_text requires find and replace.")
        if find_value not in current:
            raise ValueError(f"replace_text could not find target text in selector {selector!r}.")
        updated = current.replace(find_value, replace_value, 1)
        backup_name = step.get("backup_name", "before-edit")
        backup_path = output_dir / f"{backup_name}.txt"
        if not backup_path.exists():
            backup_path.write_text(current, encoding="utf-8")
            summary.setdefault("artifacts", []).append(str(backup_path))
        await write_locator_content(page, selector, updated, target)
        after_name = step.get("after_name", "after-edit")
        after_path = output_dir / f"{after_name}.txt"
        after_path.write_text(updated, encoding="utf-8")
        summary.setdefault("artifacts", []).append(str(after_path))
        return

    if action == "click":
        await page.locator(step["selector"]).first.click()
        return

    if action == "dblclick":
        await page.locator(step["selector"]).first.dblclick()
        return

    if action == "press":
        await page.locator(step["selector"]).first.press(step["key"])
        return

    if action == "assert_contains":
        content = await read_locator_content(page, step["selector"], step.get("target", "auto"))
        expected = step["text"]
        if expected not in content:
            raise AssertionError(f"Expected text not found in selector {step['selector']!r}: {expected!r}")
        return

    raise ValueError(f"Unsupported action: {action}")


async def execute(config: Dict[str, Any]) -> Dict[str, Any]:
    browser = config.get("browser", {})
    page_config = config.get("page", {})
    output_dir = build_output_dir(config.get("output_dir"))
    summary: Dict[str, Any] = {
        "output_dir": str(output_dir),
        "status": "running",
        "artifacts": [],
        "steps": config.get("steps", []),
    }

    async with async_playwright() as playwright:
        session = await connect_or_launch(
            playwright=playwright,
            browser_name=browser.get("name", "chrome"),
            cdp_url=browser.get("cdp_url"),
            user_data_dir=browser.get("user_data_dir"),
            profile_dir=browser.get("profile_dir"),
            start_url=page_config.get("url"),
            headless=bool(browser.get("headless", False)),
        )
        try:
            page = session.page
            if page_config.get("wait_selector"):
                await page.locator(page_config["wait_selector"]).first.wait_for(
                    state=page_config.get("wait_state", "visible"),
                    timeout=int(page_config.get("wait_timeout_ms", 30000)),
                )

            html_path = output_dir / "page.html"
            html_path.write_text(await page.content(), encoding="utf-8")
            summary["artifacts"].append(str(html_path))

            text_path = output_dir / "page.txt"
            text_path.write_text(await page.locator("body").inner_text(), encoding="utf-8")
            summary["artifacts"].append(str(text_path))

            screenshot_path = output_dir / "page.png"
            await page.screenshot(path=str(screenshot_path), full_page=True)
            summary["artifacts"].append(str(screenshot_path))

            for index, step in enumerate(config.get("steps", []), start=1):
                await run_step(page, step, output_dir, summary)
                summary.setdefault("completed_steps", []).append(index)

            final_html_path = output_dir / "page-final.html"
            final_html_path.write_text(await page.content(), encoding="utf-8")
            summary["artifacts"].append(str(final_html_path))

            final_shot = output_dir / "page-final.png"
            await page.screenshot(path=str(final_shot), full_page=True)
            summary["artifacts"].append(str(final_shot))
            summary["status"] = "ok"
            return summary
        finally:
            await session.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a live browser inspection/edit workflow.")
    parser.add_argument("--config", required=True, help="Path to JSON config file.")
    parser.add_argument(
        "--summary-json",
        default="",
        help="Optional path to write the final summary JSON. Defaults to <output_dir>/summary.json.",
    )
    return parser.parse_args()


async def main() -> int:
    args = parse_args()
    config = load_config(expand_path(args.config))
    try:
        summary = await execute(config)
    except (AssertionError, PlaywrightError, ValueError) as error:
        failure = {
            "status": "error",
            "error": str(error),
        }
        print(json.dumps(failure, ensure_ascii=False, indent=2))
        return 1

    summary_path = Path(args.summary_json) if args.summary_json else Path(summary["output_dir"]) / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
