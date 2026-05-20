from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Any

from session_manager import PersistentSession
from utils import GENERATED_DIR, human_click, human_delay, human_mouse_move, read_json, security_challenge_detected, stable_hash, utc_now, write_json


class LinkedInApplyPreparer:
    """Prepara dados de Easy Apply sem enviar candidatura."""

    async def prepare(self, job: dict[str, Any]) -> Path:
        async with PersistentSession("linkedin", headless=False) as context:
            page = context.pages[0] if context.pages else await context.new_page()
            await page.goto(job["url"], wait_until="domcontentloaded")
            if await security_challenge_detected(page):
                raise RuntimeError("LinkedIn apresentou desafio de seguranca. Preparacao interrompida para revisao humana.")
            await human_delay(1500, 3000)
            await human_mouse_move(page)

            easy_apply_button = page.locator(
                "button:has-text('Easy Apply'), button:has-text('Candidatura simplificada')"
            ).first
            easy_apply_available = await easy_apply_button.count() > 0

            questions: list[str] = []
            if easy_apply_available:
                await human_click(easy_apply_button, page)
                await human_delay(1000, 1800)
                questions = await page.locator("label, legend").evaluate_all(
                    "nodes => nodes.map(n => (n.innerText || '').trim()).filter(Boolean)"
                )
                await page.keyboard.press("Escape")

            payload = {
                "job_id": stable_hash(job.get("url", ""), job.get("title", "")),
                "title": job.get("title"),
                "company": job.get("company"),
                "url": job.get("url"),
                "easy_apply_available": easy_apply_available,
                "questions": questions,
                "status": "ready_for_human_review",
                "prepared_at": utc_now(),
                "safety_note": "Candidatura nao enviada. Revisao humana obrigatoria.",
            }
            output = GENERATED_DIR / "answers" / f"linkedin-apply-{payload['job_id']}.json"
            write_json(output, payload)
            return output


def load_job(path: Path) -> dict[str, Any]:
    if path.suffix.lower() == ".json":
        return read_json(path, {})
    text = path.read_text(encoding="utf-8")
    fields: dict[str, Any] = {"description": text}
    for line in text.splitlines():
        if line.lower().startswith("company:"):
            fields["company"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("url:"):
            fields["url"] = line.split(":", 1)[1].strip()
        elif line.startswith("# "):
            fields["title"] = line[2:].strip()
    return fields


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara Easy Apply sem enviar.")
    parser.add_argument("--job-file", required=True)
    args = parser.parse_args()
    job = load_job(Path(args.job_file))
    output = asyncio.run(LinkedInApplyPreparer().prepare(job))
    print(f"Preparacao salva em {output}")


if __name__ == "__main__":
    main()
