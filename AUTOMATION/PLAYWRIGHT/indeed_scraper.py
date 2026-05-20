from __future__ import annotations

import argparse
import asyncio
from typing import Any
from urllib.parse import quote_plus

from session_manager import PersistentSession
from utils import human_delay, human_scroll, save_job_markdown, stable_hash, utc_now


def indeed_search_url(keywords: str, location: str = "") -> str:
    url = f"https://www.indeed.com/jobs?q={quote_plus(keywords)}"
    if location:
        url += f"&l={quote_plus(location)}"
    return url


class IndeedScraper:
    def __init__(self, limit: int = 10) -> None:
        self.limit = limit

    async def search(self, keywords: str, location: str = "") -> list[dict[str, Any]]:
        async with PersistentSession("indeed", headless=False) as context:
            page = context.pages[0] if context.pages else await context.new_page()
            await page.goto(indeed_search_url(keywords, location), wait_until="domcontentloaded")
            await human_delay(1600, 3000)
            await human_scroll(page, steps=4)
            cards = await page.locator("a[href*='/viewjob']").evaluate_all(
                """links => [...links].map(a => ({
                    title: (a.innerText || '').trim(),
                    url: new URL(a.getAttribute('href'), location.origin).href
                }))"""
            )
            jobs: list[dict[str, Any]] = []
            seen: set[str] = set()
            for card in cards:
                url = (card.get("url") or "").split("&")[0]
                if not url or url in seen:
                    continue
                seen.add(url)
                job = {
                    "title": card.get("title") or "Indeed Job",
                    "company": "Unknown",
                    "location": location or "Unknown",
                    "url": url,
                    "description": "",
                    "source": "indeed",
                    "captured_at": utc_now(),
                }
                job["description_hash"] = stable_hash(job["title"], job["url"])
                jobs.append(job)
                if len(jobs) >= self.limit:
                    break
            return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Indeed scraper seguro.")
    parser.add_argument("--keywords", required=True)
    parser.add_argument("--location", default="")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    jobs = asyncio.run(IndeedScraper(args.limit).search(args.keywords, args.location))
    for job in jobs:
        save_job_markdown(job)
    print(f"{len(jobs)} vaga(s) salvas em JOBS/pending.")


if __name__ == "__main__":
    main()
