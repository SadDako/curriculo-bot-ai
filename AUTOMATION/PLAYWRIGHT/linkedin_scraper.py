from __future__ import annotations

import argparse
import asyncio
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from session_manager import PersistentSession
from utils import (
    append_unique_application,
    GENERATED_DIR,
    human_delay,
    human_mouse_move,
    human_reading_pause,
    human_scroll,
    linkedin_search_url,
    normalize_text,
    save_job_json,
    save_job_markdown,
    security_challenge_detected,
    slugify,
    slugify_job_name,
    stable_hash,
    utc_now,
)


# Selectors are grouped by intent and ordered from semantic/stable to broad
# fallbacks. LinkedIn changes class names often, so parsing should not depend
# on a single BEM class.

_TITLE_SELECTORS = [
    "[data-test-job-title]",
    ".job-details-jobs-unified-top-card__job-title h1",
    ".jobs-unified-top-card__job-title h1",
    ".jobs-unified-top-card h1",
    ".top-card-layout__title",
    "main h1",
    "h1",
]

_COMPANY_SELECTORS = [
    "[data-test-job-card-company-name]",
    "[data-test-job-company-name]",
    ".job-details-jobs-unified-top-card__company-name a",
    ".jobs-unified-top-card__company-name a",
    ".jobs-unified-top-card__subtitle-primary-grouping a[href*='/company/']",
    ".artdeco-entity-lockup__subtitle a[href*='/company/']",
    ".topcard__org-name-link",
    "main a[href*='/company/']",
    "a[href*='/company/'][data-tracking-control-name]",
    "a[href*='/company/']",
]

_LOCATION_SELECTORS = [
    "[data-test-job-location]",
    ".job-details-jobs-unified-top-card__primary-description-container .tvm__text",
    ".jobs-unified-top-card__primary-description-without-tagline .tvm__text",
    ".jobs-unified-top-card__primary-description-container .tvm__text",
    ".jobs-unified-top-card__bullet",
    ".topcard__flavor--bullet",
    ".topcard__flavor",
    ".artdeco-entity-lockup__caption",
    "[class*='location']",
]

_DESCRIPTION_SELECTORS = [
    "#job-details",
    "[data-test-job-description]",
    ".jobs-description-content__text--stretch",
    ".jobs-description-content__text",
    ".jobs-description__content",
    ".jobs-box__html-content",
    ".description__text",
    "[class*='jobs-description-content']",
    "[class*='jobs-description']",
    "main article",
    "article",
]

_SEARCH_READY_SELECTORS = [
    "a.job-card-container__link[href*='/jobs/view/']",
    "a.job-card-list__title--link[href*='/jobs/view/']",
    ".jobs-search-results-list a[href*='/jobs/view/']",
    "[class*='jobs-search-results'] a[href*='/jobs/view/']",
    "a[href*='/jobs/view/']",
]

_CONTENT_READY_SELECTORS = [
    *_DESCRIPTION_SELECTORS[:8],
    *_TITLE_SELECTORS[:6],
]

_EASY_APPLY_SELECTORS = [
    "button[aria-label*='Easy Apply' i]",
    "button[aria-label*='Candidatura simplificada' i]",
    "button:has-text('Easy Apply')",
    "button:has-text('Candidatura simplificada')",
]

_EXPAND_DESCRIPTION_SELECTORS = [
    "button[aria-expanded='false']:has-text('Ver mais')",
    "button[aria-expanded='false']:has-text('Show more')",
    "button:has-text('Ver mais')",
    "button:has-text('Mostrar mais')",
    "button:has-text('Show more')",
    "button:has-text('See more')",
    "button[aria-label*='Ver mais' i]",
    "button[aria-label*='Mostrar mais' i]",
    "button[aria-label*='Show more' i]",
    "[class*='show-more'] button",
    "[class*='show-more']",
]

_CONTENT_READY_TIMEOUT_MS = 18000
_FIELD_TIMEOUT_MS = 9000
_SEARCH_READY_TIMEOUT_MS = 18000
_GOTO_TIMEOUT_MS = 35000
_MAX_ATTEMPTS = 3


class InvalidLinkedInPage(Exception):
    """Raised when LinkedIn loaded a page that cannot be parsed as requested."""


@dataclass(frozen=True)
class ParseResult:
    text: str
    selector: str = ""


def _log(level: str, msg: str, **context: Any) -> None:
    fields = " ".join(f"{key}={value!r}" for key, value in context.items() if value not in ("", None))
    line = f"[{utc_now()}] [LINKEDIN] [{level.upper()}] {msg}"
    if fields:
        line = f"{line} | {fields}"
    print(line, flush=True)
    try:
        log_path = GENERATED_DIR.parent / "LOGS" / "automation_events.md"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"- {line}\n")
    except Exception:
        pass


def _plain_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return normalize_text(ascii_text)


def _clean_text(value: str) -> str:
    return re.sub(r"[ \t\r\f\v]+", " ", value or "").strip()


def _looks_like_placeholder(value: str) -> bool:
    text = _plain_text(value)
    return text in {"", "linkedin", "linkedin job", "jobs", "vagas", "vaga"}


class LinkedInScraper:
    def __init__(self, limit: int = 10) -> None:
        self.limit = limit

    async def search(self, keywords: str, location: str = "") -> list[dict[str, Any]]:
        async with PersistentSession("linkedin", headless=False) as context:
            page = context.pages[0] if context.pages else await context.new_page()
            await self._prepare_page(page)

            search_url = linkedin_search_url(keywords, location)
            _log("info", "starting search", keywords=keywords, location=location, limit=self.limit)
            await self._goto_with_retry(page, search_url, "search")
            await self._ensure_valid_page(page, expected="search")

            if not await self._wait_for_search_results(page, search_url):
                raise InvalidLinkedInPage("LinkedIn search results were not detected.")

            await self._stabilize_spa(page)
            await human_delay(900, 1800)
            await human_mouse_move(page)
            await human_scroll(page, steps=4)
            await self._stabilize_spa(page)

            urls = await self._collect_job_urls(page)
            _log("info", "job urls collected", count=len(urls))

            jobs: list[dict[str, Any]] = []
            seen: set[str] = set()
            for url in urls:
                if not url or url in seen:
                    continue
                seen.add(url)

                position = len(jobs) + 1
                _log("info", "extracting job", index=position, limit=self.limit, url=url)
                detail_page = await context.new_page()
                await self._prepare_page(detail_page)
                try:
                    detail = await self._extract_detail_with_retry(detail_page, url, "LinkedIn Job")
                    jobs.append(detail)
                    _log(
                        "info",
                        "job extracted",
                        title=detail["title"],
                        company=detail["company"],
                        location=detail["location"],
                        description_chars=len(detail["description"]),
                    )
                except RuntimeError:
                    raise
                except Exception as exc:
                    _log("error", "job skipped after extraction failure", url=url, error=type(exc).__name__, detail=str(exc))
                    continue
                finally:
                    try:
                        await detail_page.close()
                    except Exception:
                        pass

                if len(jobs) % 4 == 0:
                    await human_reading_pause(20000, 60000)
                if len(jobs) >= self.limit:
                    break

            _log("info", "search finished", extracted=len(jobs), requested=self.limit)
            return jobs

    async def extract_detail(self, page: Any, url: str, fallback_title: str) -> dict[str, Any]:
        await self._goto_with_retry(page, url, "job-detail")
        await self._ensure_valid_page(page, expected="detail")

        await human_delay(700, 1500)
        await human_mouse_move(page)

        content_ready = await self._wait_for_any(
            page, _CONTENT_READY_SELECTORS, _CONTENT_READY_TIMEOUT_MS
        )
        if not content_ready:
            await self._save_diagnostics(page, "detail-content-not-ready")
            _log("warning", "job content not detected; parsing fallbacks will run", url=url)

        await human_scroll(page, steps=3)
        await self._stabilize_spa(page)
        await self._try_expand_description(page)
        await self._stabilize_spa(page)

        title_result = await self._first_text(page, _TITLE_SELECTORS, timeout_ms=_FIELD_TIMEOUT_MS, max_len=180)
        company_result = await self._first_text(page, _COMPANY_SELECTORS, timeout_ms=_FIELD_TIMEOUT_MS, max_len=160)
        location_result = await self._first_text(page, _LOCATION_SELECTORS, timeout_ms=_FIELD_TIMEOUT_MS, max_len=220)
        description_result = await self._best_text(
            page,
            _DESCRIPTION_SELECTORS,
            timeout_ms=12000,
            min_len=40,
        )

        title = title_result.text
        company = self._clean_company(company_result.text)
        location = self._clean_location(location_result.text)
        description = self._clean_description(description_result.text)

        snapshot_path = ""
        parse_warnings = self._parse_warnings(title, company, description)
        if parse_warnings:
            snapshot = await self._save_html_snapshot(page, "parse-failed", url)
            snapshot_path = str(snapshot) if snapshot else ""
            _log(
                "warning",
                "job parsing has weak fields",
                url=url,
                warnings=",".join(parse_warnings),
                snapshot=snapshot_path,
                title_selector=title_result.selector,
                company_selector=company_result.selector,
                description_selector=description_result.selector,
            )

        easy_apply = await self._any_visible(page, _EASY_APPLY_SELECTORS, timeout_ms=1200)
        salary = self.extract_salary(description + "\n" + location)
        seniority = self.extract_seniority(title + "\n" + description)
        requirements = self.extract_requirements(description)
        company_url = await self._first_attr(page, _COMPANY_SELECTORS, "href")
        screenshot_path = await self.save_screenshot(
            page, company or "unknown", title or fallback_title
        )

        job = {
            "title": title or fallback_title,
            "company": company or "Unknown",
            "company_url": company_url,
            "location": location or "Unknown",
            "url": url,
            "description": description,
            "requirements": requirements,
            "salary": salary,
            "seniority": seniority,
            "easy_apply": easy_apply,
            "screenshot": str(screenshot_path) if screenshot_path else "",
            "html_snapshot": snapshot_path,
            "source": "linkedin",
            "captured_at": utc_now(),
        }
        job["description_hash"] = stable_hash(job["title"], job["company"], job["description"])
        return job

    # ------------------------------------------------------------------
    # Navigation, retry and diagnostics
    # ------------------------------------------------------------------

    async def _prepare_page(self, page: Any) -> None:
        page.set_default_timeout(12000)
        page.set_default_navigation_timeout(_GOTO_TIMEOUT_MS)

    async def _extract_detail_with_retry(self, page: Any, url: str, fallback_title: str) -> dict[str, Any]:
        last_exc: Exception | None = None
        last_job: dict[str, Any] | None = None
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                job = await self.extract_detail(page, url, fallback_title)
            except RuntimeError:
                raise
            except Exception as exc:
                last_exc = exc
                await self._save_diagnostics(page, f"extract-detail-attempt-{attempt}", url=url)
                if attempt >= _MAX_ATTEMPTS:
                    break
                _log(
                    "warning",
                    "retrying failed extraction",
                    attempt=attempt,
                    attempts=_MAX_ATTEMPTS,
                    url=url,
                    error=type(exc).__name__,
                    detail=str(exc),
                )
                await human_delay(1200 * attempt, 2600 * attempt)
                continue

            last_job = job
            if not self._job_needs_parse_retry(job) or attempt >= _MAX_ATTEMPTS:
                return job

            _log(
                "warning",
                "retrying weak parse result",
                attempt=attempt,
                attempts=_MAX_ATTEMPTS,
                url=url,
                title=job.get("title"),
                company=job.get("company"),
                description_chars=len(job.get("description", "")),
            )
            await human_delay(1200 * attempt, 2600 * attempt)

        if last_job:
            return last_job
        raise last_exc or RuntimeError("extract-detail failed")

    async def _wait_for_search_results(self, page: Any, search_url: str) -> bool:
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            if await self._wait_for_any(page, _SEARCH_READY_SELECTORS, _SEARCH_READY_TIMEOUT_MS):
                return True
            await self._save_diagnostics(page, f"search-results-not-found-attempt-{attempt}", url=search_url)
            if attempt >= _MAX_ATTEMPTS:
                return False
            _log("warning", "search results not rendered; reloading", attempt=attempt, url=search_url)
            await self._goto_with_retry(page, search_url, "search-reload")
        return False

    async def _goto_with_retry(self, page: Any, url: str, label: str) -> None:
        last_exc: Exception | None = None
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                _log("debug", "navigating", label=label, attempt=attempt, url=url)
                await page.goto(url, wait_until="domcontentloaded", timeout=_GOTO_TIMEOUT_MS)
                await self._stabilize_spa(page)
                return
            except Exception as exc:
                last_exc = exc
                await self._save_diagnostics(page, f"{label}-navigation-attempt-{attempt}", url=url)
                if attempt >= _MAX_ATTEMPTS:
                    break
                _log(
                    "warning",
                    "navigation retry scheduled",
                    label=label,
                    attempt=attempt,
                    url=url,
                    error=type(exc).__name__,
                    detail=str(exc),
                )
                await human_delay(1000 * attempt, 2400 * attempt)
        raise last_exc or RuntimeError(f"Navigation failed: {url}")

    async def _stabilize_spa(self, page: Any) -> None:
        for state, timeout in (("load", 8000), ("networkidle", 4500)):
            try:
                await page.wait_for_load_state(state, timeout=timeout)
            except Exception:
                pass
        await self._wait_for_body_stability(page, timeout_ms=4000)

    async def _wait_for_body_stability(self, page: Any, timeout_ms: int = 4000) -> None:
        deadline = time.monotonic() + timeout_ms / 1000
        previous = -1
        stable_samples = 0
        while time.monotonic() < deadline:
            try:
                current = await page.locator("body").evaluate(
                    "body => (body.innerText || '').length + document.querySelectorAll('*').length"
                )
            except Exception:
                current = -1
            if current == previous and current > 0:
                stable_samples += 1
                if stable_samples >= 2:
                    return
            else:
                stable_samples = 0
                previous = current
            await asyncio.sleep(0.35)

    async def _ensure_valid_page(self, page: Any, expected: str) -> None:
        if await security_challenge_detected(page):
            await self._save_diagnostics(page, "security-challenge")
            raise RuntimeError(
                "LinkedIn apresentou desafio de seguranca. Sessao interrompida para revisao humana."
            )

        state = await self._detect_invalid_page(page, expected=expected)
        if state:
            await self._save_diagnostics(page, f"invalid-{state}")
            raise InvalidLinkedInPage(f"Invalid LinkedIn {expected} page: {state}.")

    async def _detect_invalid_page(self, page: Any, expected: str) -> str:
        url = (page.url or "").lower()
        try:
            body = await page.locator("body").inner_text(timeout=2500)
        except Exception:
            body = ""
        text = _plain_text(body)

        if any(part in url for part in ("/login", "/checkpoint", "/authwall", "uas/login")):
            return "login-required"
        if "linkedin.com" not in url:
            return "wrong-domain"
        if expected == "detail" and "/jobs/view/" not in url and "/jobs/search/" not in url:
            return "not-a-job-detail"
        if expected == "search" and "/jobs/" not in url:
            return "not-a-job-search"

        patterns = {
            "login-required": [
                "sign in",
                "entrar",
                "join linkedin",
                "entre para ver",
                "faca login",
                "registre-se",
            ],
            "unavailable": [
                "no longer accepting applications",
                "no longer available",
                "this job is no longer",
                "vaga nao esta mais",
                "essa vaga nao esta",
                "job unavailable",
            ],
            "not-found": [
                "page not found",
                "pagina nao encontrada",
                "404",
                "something went wrong",
                "algo deu errado",
            ],
            "rate-limited": [
                "too many requests",
                "muitas solicitacoes",
                "temporarily restricted",
                "temporariamente restrita",
            ],
        }
        for label, terms in patterns.items():
            if any(term in text for term in terms):
                return label

        if expected == "detail" and len(text) < 120:
            return "empty-detail"
        if expected == "search" and len(text) < 120:
            return "empty-search"
        return ""

    async def _save_diagnostics(self, page: Any, reason: str, url: str = "") -> dict[str, str]:
        company_or_reason = slugify(reason, fallback="diagnostic")
        suffix = stable_hash(url or page.url, reason, utc_now())
        artifacts: dict[str, str] = {}

        try:
            screenshot_dir = GENERATED_DIR / "screenshots"
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            screenshot = screenshot_dir / f"linkedin-error-{company_or_reason}-{suffix}.png"
            await page.screenshot(path=str(screenshot), full_page=True)
            artifacts["screenshot"] = str(screenshot)
        except Exception:
            pass

        snapshot = await self._save_html_snapshot(page, reason, url=url)
        if snapshot:
            artifacts["html"] = str(snapshot)

        _log("warning", "diagnostics saved", reason=reason, url=url or page.url, **artifacts)
        return artifacts

    async def _save_html_snapshot(self, page: Any, reason: str, url: str = "") -> Path | None:
        try:
            folder = GENERATED_DIR / "html_snapshots"
            folder.mkdir(parents=True, exist_ok=True)
            suffix = stable_hash(url or page.url, reason, utc_now())
            path = folder / f"linkedin-{slugify(reason)}-{suffix}.html"
            html = await page.content()
            path.write_text(
                f"<!-- url: {page.url} -->\n<!-- captured_at: {utc_now()} -->\n{html}",
                encoding="utf-8",
            )
            return path
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Selectors and parsing
    # ------------------------------------------------------------------

    async def _wait_for_any(self, page: Any, selectors: list[str], timeout_ms: int) -> bool:
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            for selector in selectors:
                try:
                    if await page.locator(selector).count() > 0:
                        return True
                except Exception:
                    continue
            await asyncio.sleep(0.25)
        return False

    async def _collect_job_urls(self, page: Any) -> list[str]:
        try:
            urls = await page.evaluate(
                """
                () => {
                    const urls = new Set();
                    const add = value => {
                        if (!value) return;
                        try {
                            const url = new URL(value, location.href);
                            if (!url.hostname.includes('linkedin.com')) return;
                            const match = url.pathname.match(/\\/jobs\\/view\\/(\\d+)/);
                            if (match) urls.add(`https://www.linkedin.com/jobs/view/${match[1]}/`);
                        } catch (_) {}
                    };
                    document.querySelectorAll("a[href*='/jobs/view/']").forEach(a => add(a.href));
                    document.querySelectorAll("[data-job-id], [data-occludable-job-id], [data-entity-urn]").forEach(el => {
                        const values = [
                            el.getAttribute('data-job-id'),
                            el.getAttribute('data-occludable-job-id'),
                            el.getAttribute('data-entity-urn'),
                        ];
                        values.forEach(value => {
                            const match = String(value || '').match(/(\\d{6,})/);
                            if (match) urls.add(`https://www.linkedin.com/jobs/view/${match[1]}/`);
                        });
                    });
                    return [...urls];
                }
                """
            )
            return [url for url in urls if isinstance(url, str)]
        except Exception as exc:
            _log("warning", "job url collection failed", error=type(exc).__name__, detail=str(exc))
            return []

    async def _first_text(
        self,
        page: Any,
        selectors: list[str],
        timeout_ms: int = _FIELD_TIMEOUT_MS,
        max_len: int | None = None,
    ) -> ParseResult:
        per_selector_ms = max(700, timeout_ms // max(len(selectors), 1))
        for selector in selectors:
            text = await self._text_from_selector(page, selector, per_selector_ms, max_len=max_len)
            if text and not _looks_like_placeholder(text):
                return ParseResult(text=text, selector=selector)
        return ParseResult(text="")

    async def _best_text(
        self,
        page: Any,
        selectors: list[str],
        timeout_ms: int = _FIELD_TIMEOUT_MS,
        min_len: int = 1,
    ) -> ParseResult:
        per_selector_ms = max(900, timeout_ms // max(len(selectors), 1))
        best = ParseResult(text="")
        for selector in selectors:
            text = await self._text_from_selector(page, selector, per_selector_ms)
            if len(text) > len(best.text):
                best = ParseResult(text=text, selector=selector)
            if len(text) >= min_len:
                return ParseResult(text=text, selector=selector)
        return best

    async def _text_from_selector(
        self,
        page: Any,
        selector: str,
        timeout_ms: int,
        max_len: int | None = None,
    ) -> str:
        try:
            locator = page.locator(selector).first
            await locator.wait_for(state="attached", timeout=timeout_ms)
            text = _clean_text(await locator.inner_text(timeout=timeout_ms))
            if max_len and len(text) > max_len:
                return ""
            return text
        except PlaywrightTimeoutError:
            return ""
        except Exception:
            return ""

    async def _first_attr(
        self,
        page: Any,
        selectors: list[str],
        attr: str,
        timeout_ms: int = 2500,
    ) -> str:
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                await locator.wait_for(state="attached", timeout=timeout_ms)
                val = await locator.get_attribute(attr)
                if val:
                    return val
            except Exception:
                continue
        return ""

    async def _any_visible(self, page: Any, selectors: list[str], timeout_ms: int = 1500) -> bool:
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                await locator.wait_for(state="visible", timeout=timeout_ms)
                return True
            except Exception:
                continue
        return False

    async def _try_expand_description(self, page: Any) -> None:
        for selector in _EXPAND_DESCRIPTION_SELECTORS:
            try:
                locator = page.locator(selector).first
                await locator.wait_for(state="visible", timeout=1200)
                await locator.click(timeout=2500)
                await human_delay(400, 900)
                _log("debug", "description expanded", selector=selector)
                return
            except Exception:
                continue

    def _parse_warnings(self, title: str, company: str, description: str) -> list[str]:
        warnings: list[str] = []
        if not title or _looks_like_placeholder(title):
            warnings.append("missing_title")
        if not company or _looks_like_placeholder(company):
            warnings.append("missing_company")
        if len(_plain_text(description)) < 80:
            warnings.append("short_description")
        return warnings

    def _job_needs_parse_retry(self, job: dict[str, Any]) -> bool:
        return bool(
            _looks_like_placeholder(job.get("title", ""))
            or job.get("company") in {"", "Unknown"}
            or len(_plain_text(job.get("description", ""))) < 80
        )

    def _clean_company(self, raw: str) -> str:
        text = _clean_text(raw).splitlines()[0].strip() if raw else ""
        text = re.sub(r"\s+(ver|view)\s+.*$", "", text, flags=re.IGNORECASE).strip()
        return text[:140]

    def _clean_location(self, raw: str) -> str:
        if not raw:
            return ""
        lines = [_clean_text(line) for line in raw.splitlines() if _clean_text(line)]
        for line in lines:
            if len(line) <= 160 and not re.search(r"\b(ago|candidaturas?|applicants?|promovida)\b", line, flags=re.I):
                return line[:140]
        return _clean_text(raw)[:140]

    def _clean_description(self, raw: str) -> str:
        text = (raw or "").replace("\u200b", "")
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()

    # ------------------------------------------------------------------
    # Compatibility with external modules
    # ------------------------------------------------------------------

    async def safe_text(self, page: Any, selector: str) -> str:
        return await self._text_from_selector(page, selector, _FIELD_TIMEOUT_MS)

    async def safe_attr(self, page: Any, selector: str, attr: str) -> str:
        return await self._first_attr(page, [selector], attr, timeout_ms=4000)

    async def save_screenshot(self, page: Any, company: str, title: str) -> Any:
        try:
            folder = GENERATED_DIR / "screenshots"
            folder.mkdir(parents=True, exist_ok=True)
            _job_slug = slugify_job_name({"company": company, "title": title, "url": page.url})
            path = folder / f"linkedin-{_job_slug}.png"
            await page.screenshot(path=str(path), full_page=True)
            return path
        except Exception as exc:
            _log("warning", "screenshot failed", error=type(exc).__name__, detail=str(exc))
            return None

    # ------------------------------------------------------------------
    # Structured field extractors
    # ------------------------------------------------------------------

    def extract_salary(self, text: str) -> str:
        patterns = [
            r"(?:salario|faixa salarial|remuneracao|bolsa)[^\n\.]{0,80}R\$\s?\d[\d\.\,]*(?:\s?(?:a|-|ate)\s?R?\$?\s?\d[\d\.\,]*)?",
            r"R\$\s?\d[\d\.\,]*\s?(?:a|-|ate)\s?R?\$?\s?\d[\d\.\,]*",
            r"\d[\d\.\,]*\s?(?:BRL|USD|EUR)",
        ]
        normalized = _plain_text(text)
        if any(term in normalized for term in ["cartao caju", "vale refeicao", "vale alimentacao", "auxilio creche"]):
            salary_context = any(term in normalized for term in ["salario", "faixa salarial", "remuneracao", "bolsa"])
            if not salary_context:
                return ""
        for pattern in patterns:
            match = re.search(pattern, normalized, flags=re.IGNORECASE)
            if match:
                return match.group(0).strip()
        return ""

    def extract_seniority(self, text: str) -> str:
        levels = [
            ("estagio", ["estagio", "internship"]),
            ("trainee", ["trainee"]),
            ("junior", ["junior", "jr"]),
            ("pleno", ["pleno", "mid-level", "mid level"]),
            ("senior", ["senior", "sr", "especialista", "tech lead"]),
        ]
        normalized = _plain_text(text)
        found = [label for label, terms in levels if any(term in normalized for term in terms)]
        return ", ".join(found)

    def extract_requirements(self, description: str) -> list[str]:
        lines = [line.strip(" -*\t") for line in description.splitlines()]
        keywords = [
            "python", "c#", ".net", "javascript", "typescript", "sql",
            "api", "rest", "git", "linux", "docker", "aws", "react",
            "playwright", "selenium", "automacao", "node",
            "fastapi", "django", "flask", "spring", "java", "kotlin",
        ]
        normalized_description = _plain_text(description)
        requirements: list[str] = []
        for line in lines:
            lower = _plain_text(line)
            if 4 <= len(line) <= 220 and any(keyword in lower for keyword in keywords):
                requirements.append(line)
        if requirements:
            return requirements[:15]
        found = sorted({kw for kw in keywords if kw in normalized_description})
        return found[:15]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

async def run_search(keywords: str, location: str, limit: int) -> list[dict[str, Any]]:
    scraper = LinkedInScraper(limit=limit)
    jobs = await scraper.search(keywords, location)
    saved = 0
    for job in jobs:
        save_job_markdown(job)
        save_job_json(job)
        record = {
            "id": stable_hash(job["url"], job["description"]),
            "title": job["title"],
            "company": job["company"],
            "location": job["location"],
            "url": job["url"],
            "source": "linkedin",
            "status": "pending",
            "easy_apply": job["easy_apply"],
            "salary": job.get("salary", ""),
            "seniority": job.get("seniority", ""),
            "requirements": job.get("requirements", []),
            "screenshot": job.get("screenshot", ""),
            "html_snapshot": job.get("html_snapshot", ""),
            "captured_at": job["captured_at"],
            "description_hash": job["description_hash"],
        }
        added, reason = append_unique_application(record)
        if added:
            saved += 1
        else:
            _log("info", "duplicate ignored", reason=reason, title=job["title"])
    _log("info", "applications file updated", saved=saved)
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="LinkedIn job scraper seguro.")
    parser.add_argument("--keywords", required=True)
    parser.add_argument("--location", default="")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    jobs = asyncio.run(run_search(args.keywords, args.location, args.limit))
    ok = sum(1 for j in jobs if j.get("description"))
    print(f"\n{len(jobs)} vaga(s) capturadas -- {ok} com descricao completa.", flush=True)
    if ok < len(jobs):
        print(
            f"  AVISO: {len(jobs) - ok} vaga(s) sem descricao. Verifique o login LinkedIn "
            "e tente novamente: python run.py linkedin-login",
            flush=True,
        )
    sys.exit(0)


if __name__ == "__main__":
    main()
