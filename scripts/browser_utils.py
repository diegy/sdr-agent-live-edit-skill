from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Page, Playwright


@dataclass
class BrowserSession:
    playwright: Playwright
    browser: Optional[Browser]
    context: BrowserContext
    page: Page
    mode: str

    async def close(self) -> None:
        try:
            await self.context.close()
        finally:
            if self.browser is not None:
                await self.browser.close()
            await self.playwright.stop()


def resolve_browser_executable(browser_name: str) -> str:
    browser_key = (browser_name or "chrome").strip().lower()
    mapping = {
        "chromium": "",
        "chrome": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "edge": "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    }
    if browser_key not in mapping:
        raise ValueError(f"Unsupported browser '{browser_name}'. Supported: chromium, chrome, edge.")

    executable = mapping[browser_key]
    if browser_key == "chromium":
        return executable
    if not Path(executable).exists():
        raise FileNotFoundError(f"Browser executable not found: {executable}")
    return executable


def expand_path(path_value: str) -> str:
    return str(Path(os.path.expanduser(path_value)).resolve())


async def connect_or_launch(
    playwright: Playwright,
    browser_name: str,
    cdp_url: Optional[str],
    user_data_dir: Optional[str],
    profile_dir: Optional[str],
    start_url: Optional[str],
    headless: bool = False,
) -> BrowserSession:
    if cdp_url:
        browser = await playwright.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0] if browser.contexts else await browser.new_context()
        page = context.pages[0] if context.pages else await context.new_page()
        if start_url:
            await page.goto(start_url, wait_until="domcontentloaded")
        return BrowserSession(
            playwright=playwright,
            browser=browser,
            context=context,
            page=page,
            mode="cdp",
        )

    if not user_data_dir:
        raise ValueError("user_data_dir is required when cdp_url is not provided.")

    executable_path = resolve_browser_executable(browser_name)
    launch_args = []
    if profile_dir:
        launch_args.append(f"--profile-directory={profile_dir}")

    launch_kwargs = {
        "user_data_dir": expand_path(user_data_dir),
        "headless": headless,
        "args": launch_args,
    }
    if executable_path:
        launch_kwargs["executable_path"] = executable_path

    context = await playwright.chromium.launch_persistent_context(
        **launch_kwargs,
    )
    page = context.pages[0] if context.pages else await context.new_page()
    if start_url:
        await page.goto(start_url, wait_until="domcontentloaded")
    return BrowserSession(
        playwright=playwright,
        browser=None,
        context=context,
        page=page,
        mode="persistent",
    )
