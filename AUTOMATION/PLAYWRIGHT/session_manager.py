from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from playwright.async_api import BrowserContext, async_playwright

from stealth import DEFAULT_BROWSER_ARGS, apply_stealth
from utils import SESSION_DIR, choose_browser_profile, choose_user_agent, human_delay


load_dotenv()


class PersistentSession:
    def __init__(
        self,
        name: str = "linkedin",
        headless: bool = False,
        slow_mo: int = 50,
        viewport: dict[str, int] | None = None,
        profile_name: str = "default_desktop",
    ) -> None:
        self.name = name
        self.headless = headless
        self.slow_mo = slow_mo
        self.profile = choose_browser_profile(profile_name)
        self.viewport = viewport or self.profile.get("viewport") or {"width": 1366, "height": 900}
        self.playwright: Any | None = None
        self.context: BrowserContext | None = None

    @property
    def user_data_dir(self) -> Path:
        return SESSION_DIR / self.name

    async def __aenter__(self) -> BrowserContext:
        if os.getenv("ENABLE_BROWSER_AUTOMATION", "false").strip().lower() != "true":
            raise RuntimeError("Browser automation is disabled. Set ENABLE_BROWSER_AUTOMATION=true in .env to run it.")
        self.playwright = await async_playwright().start()
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        self.context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.user_data_dir),
            headless=self.headless,
            slow_mo=self.slow_mo,
            viewport=self.viewport,
            locale=self.profile.get("locale", "pt-BR"),
            timezone_id=self.profile.get("timezone_id", "America/Sao_Paulo"),
            device_scale_factor=self.profile.get("device_scale_factor", 1),
            is_mobile=self.profile.get("is_mobile", False),
            has_touch=self.profile.get("has_touch", False),
            color_scheme=self.profile.get("color_scheme", "light"),
            user_agent=choose_user_agent(),
            args=DEFAULT_BROWSER_ARGS,
        )
        await apply_stealth(self.context)
        return self.context

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        try:
            if self.context:
                await self.context.close()
        finally:
            if self.playwright:
                await self.playwright.stop()


async def open_login_session(url: str = "https://www.linkedin.com/login") -> None:
    async with PersistentSession("linkedin", headless=False) as context:
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        await human_delay(60_000, 60_000)
