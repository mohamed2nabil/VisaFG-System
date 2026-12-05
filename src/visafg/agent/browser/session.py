"""Visible, request-scoped Chromium session (T8.1, D-031).

The browser is launched stock: no user-agent, viewport, locale, timezone, or
stealth overrides. The session never contacts the real provider.
"""
from __future__ import annotations

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

from visafg.agent.browser.profiles import RequestProfile


class BrowserSessionError(Exception):
    code = "BROWSER_UNAVAILABLE"
    retryable = True


class BrowserSession:
    def __init__(
        self,
        profile: RequestProfile,
        *,
        headless: bool = False,
        slow_mo_ms: int = 0,
    ) -> None:
        self.profile = profile
        self.headless = headless
        self.slow_mo_ms = slow_mo_ms
        self._playwright = None
        self._context = None
        self._page: Page | None = None

    def open(self) -> Page:
        if self._page is not None:
            return self._page
        try:
            self._playwright = sync_playwright().start()
            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.profile.path),
                headless=self.headless,
                slow_mo=self.slow_mo_ms,
            )
            self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        except PlaywrightError as exc:
            self.close()
            raise BrowserSessionError("The browser could not start; the task can retry.") from exc
        return self._page

    @property
    def page(self) -> Page:
        if self._page is None:
            raise BrowserSessionError("The browser session is not open.")
        return self._page

    @property
    def is_open(self) -> bool:
        return self._page is not None

    def close(self) -> None:
        try:
            if self._context is not None:
                self._context.close()
        except PlaywrightError:
            pass
        finally:
            self._context = None
            self._page = None
            if self._playwright is not None:
                try:
                    self._playwright.stop()
                except Exception:
                    pass
                self._playwright = None

    def __enter__(self) -> BrowserSession:
        self.open()
        return self

    def __exit__(self, *_exc) -> None:
        self.close()
