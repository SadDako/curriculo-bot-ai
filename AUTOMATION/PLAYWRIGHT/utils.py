from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "DATA"
JOBS_DIR = PROJECT_ROOT / "JOBS"
GENERATED_DIR = PROJECT_ROOT / "GENERATED"
SESSION_DIR = Path(os.getenv("JOBAGENT_SESSION_DIR", PROJECT_ROOT / ".sessions"))
ANTI_DETECTION_DIR = PROJECT_ROOT / "AUTOMATION" / "ANTI_DETECTION"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify(value: str, fallback: str = "item") -> str:
    text = repair_mojibake_text(value)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return normalized[:90] or fallback


def extract_linkedin_job_id(url: str) -> str:
    """Extrai o ID numérico da vaga a partir de uma URL do LinkedIn.

    Ex.: https://www.linkedin.com/jobs/view/4413861570/ → '4413861570'
    Retorna string vazia se o padrão não for encontrado.
    """
    match = re.search(r"/jobs/view/(\d+)", url or "")
    return match.group(1) if match else ""


def sanitize_unicode(value: str) -> str:
    """Normaliza unicode: repara mojibake, aplica NFKD e remove combining chars.

    Usado como base para slugs e comparações normalizadas.
    """
    text = repair_mojibake_text(str(value or ""))
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def normalize_slug(value: str, max_len: int = 40) -> str:
    """Converte texto em slug ASCII lowercase com hífens, truncado em max_len.

    Diferente de slugify(): sem fallback, sem limite fixo de 90 chars,
    pensado para compor partes de um slug maior em slugify_job_name().
    """
    text = sanitize_unicode(value).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    result = text[:max_len].rstrip("-")
    return result


def slugify_job_name(job: dict) -> str:
    """Gera slug de nome de arquivo determinístico e legível para uma vaga.

    Formato alvo: {empresa}-{titulo}-{jobid}
    Exemplos:
        jobgether-backend-developer-csharp-junior-4413861570
        nexxto-desenvolvedor-fullstack-junior-4411359175
        mind-house-programador-full-stack-4410303155

    Cadeia de fallback para empresa:
        1. campo 'company'
        2. domínio de 'company_url'
        3. domínio da URL da vaga (exceto linkedin.com)
        4. apenas job ID (se disponível)
        5. hash curto

    O LinkedIn job ID é usado como âncora de unicidade quando disponível.
    Para vagas sem job ID, um hash de 8 chars é anexado.
    """
    _BAD_COMPANIES = {"", "unknown", "n-a", "none", "linkedin", "company", "empresa", "n/a"}
    _GENERIC_TITLE_WORDS = {"linkedin", "job", "vaga", "untitled", "position", "oportunidade", "cargo"}

    url = str(job.get("url", "") or "")
    job_id = extract_linkedin_job_id(url)

    # --- Slug da empresa ---
    company_raw = str(job.get("company", "") or "")
    company_slug = normalize_slug(company_raw, max_len=25)

    if company_slug in _BAD_COMPANIES:
        # Fallback 2: domínio de company_url
        company_url = str(job.get("company_url", "") or "")
        m = re.search(r"https?://(?:www\.)?([^/]+)", company_url)
        if m:
            company_slug = normalize_slug(m.group(1).split(".")[0], max_len=25)

    if company_slug in _BAD_COMPANIES:
        # Fallback 3: domínio da URL da vaga
        m = re.search(r"https?://(?:www\.)?([^/]+)", url)
        if m:
            domain = m.group(1).split(".")[0]
            if domain not in {"linkedin", "www", ""}:
                company_slug = normalize_slug(domain, max_len=25)

    if company_slug in _BAD_COMPANIES:
        company_slug = ""

    # --- Slug do título ---
    title_raw = str(job.get("title", "") or "")
    title_slug = normalize_slug(title_raw, max_len=45)
    # Descarta títulos compostos apenas por palavras genéricas
    title_words = {w for w in title_slug.split("-") if w} - _GENERIC_TITLE_WORDS
    if not title_words:
        title_slug = ""

    # --- Monta slug final ---
    parts = [p for p in [company_slug, title_slug] if p]

    if job_id:
        parts.append(job_id)
        slug = "-".join(parts) if parts else job_id
    elif parts:
        # Sem job ID: hash curto como âncora de unicidade
        anchor = stable_hash(url, title_raw, company_raw)[:8]
        slug = "-".join(parts) + "-" + anchor
    else:
        # Fallback total: hash longo
        slug = stable_hash(url, title_raw, company_raw)

    return slug[:120]


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", repair_mojibake_text(value)).strip().lower()


def _mojibake_score(value: str) -> int:
    markers = ("Ã", "Â", "â€", "�")
    return sum(value.count(marker) for marker in markers)


def repair_mojibake_text(value: str) -> str:
    text = str(value or "")
    if not any(marker in text for marker in ("Ã", "Â", "â", "�")):
        return text.replace("\ufeff", "").strip()
    best = text
    best_score = _mojibake_score(text)
    for encoding in ("latin1", "cp1252"):
        try:
            candidate = text.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        candidate_score = _mojibake_score(candidate)
        if candidate_score < best_score:
            best = candidate
            best_score = candidate_score
    return best.replace("\ufeff", "").strip()


def sanitize_json_data(value: Any) -> Any:
    if isinstance(value, str):
        return repair_mojibake_text(value)
    if isinstance(value, list):
        return [sanitize_json_data(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_json_data(item) for key, item in value.items()}
    return value


def stable_hash(*parts: str) -> str:
    payload = "|".join(normalize_text(part) for part in parts if part)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def application_quality(record: dict[str, Any]) -> tuple[int, int, int, int, int]:
    title = normalize_text(record.get("title", ""))
    company = normalize_text(record.get("company", ""))
    description = record.get("description", "") or ""
    decision_rank = {"invalid": 0, "reject": 1, "review": 2, "save": 3, "pending": 3, "apply": 4}
    status = normalize_text(record.get("decision") or record.get("status") or "")
    return (
        int(record.get("confidence_score", 0) or 0),
        len(description),
        0 if title in {"", "linkedin job", "untitled job"} else 1,
        0 if company in {"", "unknown", "n/a"} else 1,
        decision_rank.get(status, 0),
    )


def append_unique_application(record: dict[str, Any]) -> tuple[bool, str]:
    path = DATA_DIR / "applications.json"
    record = sanitize_json_data(record)
    applications = sanitize_json_data(read_json(path, []))
    duplicate = find_duplicate_index(record, applications)
    if duplicate:
        index, duplicate_reason = duplicate
        if application_quality(record) >= application_quality(applications[index]):
            applications[index] = {**applications[index], **record}
            write_json(path, applications)
            return True, f"updated_{duplicate_reason}"
        return False, duplicate_reason

    applications.append(record)
    write_json(path, applications)
    return True, "created"


def find_duplicate_index(record: dict[str, Any], applications: list[dict[str, Any]]) -> tuple[int, str] | None:
    url = normalize_text(record.get("url", ""))
    title = normalize_text(record.get("title", ""))
    company = normalize_text(record.get("company", ""))
    description_hash = record.get("description_hash")

    for index, item in enumerate(applications):
        if url and normalize_text(item.get("url", "")) == url:
            return index, "duplicate_url"
        if title and company and company != "unknown":
            same_title = normalize_text(item.get("title", "")) == title
            same_company = normalize_text(item.get("company", "")) == company
            if same_title and same_company:
                return index, "duplicate_company_title"
        if description_hash and item.get("description_hash") == description_hash:
            return index, "duplicate_description"
    return None


def find_duplicate(record: dict[str, Any], applications: list[dict[str, Any]]) -> str | None:
    duplicate = find_duplicate_index(record, applications)
    return duplicate[1] if duplicate else None


async def human_delay(min_ms: int = 350, max_ms: int = 1400) -> None:
    await asyncio.sleep(random.uniform(min_ms / 1000, max_ms / 1000))


def choose_browser_profile(name: str = "default_desktop") -> dict[str, Any]:
    config = read_json(ANTI_DETECTION_DIR / "fingerprints.json", {})
    profiles = config.get("profiles", []) if isinstance(config, dict) else []
    for profile in profiles:
        if profile.get("name") == name:
            return profile
    if profiles:
        return random.choice(profiles)
    return {
        "locale": "pt-BR",
        "timezone_id": "America/Sao_Paulo",
        "viewport": {"width": 1366, "height": 900},
        "device_scale_factor": 1,
        "is_mobile": False,
        "has_touch": False,
        "color_scheme": "light",
    }


def choose_user_agent() -> str | None:
    config = read_json(ANTI_DETECTION_DIR / "user_agents.json", {})
    agents = config.get("user_agents", []) if isinstance(config, dict) else []
    values = [item.get("value") for item in agents if item.get("value")]
    return random.choice(values) if values else None


async def human_mouse_move(page: Any, target_x: int | None = None, target_y: int | None = None) -> None:
    viewport = page.viewport_size or {"width": 1366, "height": 900}
    width = int(viewport.get("width", 1366))
    height = int(viewport.get("height", 900))
    x = target_x if target_x is not None else random.randint(80, max(120, width - 120))
    y = target_y if target_y is not None else random.randint(80, max(120, height - 120))
    await page.mouse.move(x, y, steps=random.randint(8, 22))
    await human_delay(120, 520)


async def human_click(locator: Any, page: Any | None = None) -> None:
    box = await locator.bounding_box()
    if page and box:
        x = int(box["x"] + random.uniform(4, max(5, box["width"] - 4)))
        y = int(box["y"] + random.uniform(4, max(5, box["height"] - 4)))
        await human_mouse_move(page, x, y)
    await locator.click()
    await human_delay(700, 2200)


async def human_type(locator: Any, text: str, min_delay: int = 35, max_delay: int = 115) -> None:
    await locator.click()
    await human_delay(120, 350)
    for character in text:
        await locator.type(character, delay=random.randint(min_delay, max_delay))
        if random.random() < 0.04:
            await human_delay(120, 380)


async def human_scroll(page: Any, steps: int = 6) -> None:
    for _ in range(steps):
        delta = random.choice([1, -1]) * random.randint(180, 760)
        await page.mouse.wheel(0, delta)
        await human_delay(250, 950)


async def human_reading_pause(min_ms: int = 8000, max_ms: int = 35000) -> None:
    await human_delay(min_ms, max_ms)


async def security_challenge_detected(page: Any) -> bool:
    patterns = [
        "captcha",
        "security check",
        "verificacao de seguranca",
        "verificação de segurança",
        "challenge",
        "confirme que voce",
        "confirme que você",
        "unusual activity",
        "atividade incomum",
    ]
    try:
        text = normalize_text(await page.locator("body").inner_text(timeout=2500))
    except Exception:
        return False
    return any(pattern in text for pattern in patterns)


def linkedin_search_url(keywords: str, location: str = "") -> str:
    base = "https://www.linkedin.com/jobs/search/"
    params = f"?keywords={quote_plus(keywords)}"
    if location:
        params += f"&location={quote_plus(location)}"
    return base + params


def save_job_markdown(job: dict[str, Any], folder: Path | None = None) -> Path:
    job = sanitize_json_data(job)
    folder = folder or JOBS_DIR / "pending"
    folder.mkdir(parents=True, exist_ok=True)
    name = slugify_job_name(job)
    path = folder / f"{name}.md"
    salary = job.get("salary_estimation") if isinstance(job.get("salary_estimation"), dict) else {}
    estimated_min = salary.get("estimated_salary_min") or job.get("estimated_salary_min")
    estimated_max = salary.get("estimated_salary_max") or job.get("estimated_salary_max")
    currency = salary.get("estimated_currency") or job.get("estimated_currency") or "BRL"
    salary_confidence = salary.get("salary_confidence") or job.get("salary_confidence") or "n/a"
    if estimated_min and estimated_max:
        prefix = "R$" if currency == "BRL" else currency
        salary_text = f"{prefix} {int(estimated_min):,} - {prefix} {int(estimated_max):,} ({salary_confidence}% confianca)".replace(",", ".")
    else:
        salary_text = job.get("salary") or "Nao estimada"
    stack = job.get("stack_detection") if isinstance(job.get("stack_detection"), dict) else {}
    risk = job.get("risk_analysis") if isinstance(job.get("risk_analysis"), dict) else {}
    match = job.get("match_reasoning") if isinstance(job.get("match_reasoning"), dict) else {}
    ai_summary = job.get("ai_summary") if isinstance(job.get("ai_summary"), list) else []
    content = [
        "# Vaga",
        "",
        f"Titulo: {job.get('title', 'Untitled job')}",
        f"Empresa: {job.get('company', 'Unknown')}",
        f"Modelo: {job.get('work_model') or job.get('location', 'Unknown')}",
        f"Modalidade: {salary.get('contract_type') or job.get('contract_type', 'unknown')}",
        f"Faixa salarial estimada: {salary_text}",
        f"Senioridade: {job.get('seniority', 'unknown')}",
        f"Priority: {job.get('priority', 'n/a')}",
        f"Score: {job.get('score', 'n/a')}",
        f"Confidence: {job.get('confidence_score', 'n/a')}",
        f"URL: {job.get('url', '')}",
        f"Source: {job.get('source', 'unknown')}",
        f"Captured at: {job.get('captured_at', utc_now())}",
        "",
        "## AI Summary",
        "\n".join(f"- {item}" for item in ai_summary) if ai_summary else "- Ainda nao analisada.",
        "",
        "## Stack Detectada",
        "\n".join(f"- {key}: {', '.join(value) if value else 'Nao identificado'}" for key, value in stack.items()) if stack else "- Ainda nao analisada.",
        "",
        "## Risk Analysis",
        f"- Risk score: {risk.get('risk_score', 'n/a')}" if risk else "- Ainda nao analisada.",
        "",
        "## Match Reasoning",
        f"- {match.get('explanation')}" if match.get("explanation") else "- Ainda nao analisada.",
        "",
        "## Description",
        job.get("description", "").strip(),
        "",
    ]
    path.write_text("\n".join(content), encoding="utf-8")
    return path


def save_job_json(job: dict[str, Any], folder: Path | None = None) -> Path:
    job = sanitize_json_data(job)
    folder = folder or JOBS_DIR / "pending"
    folder.mkdir(parents=True, exist_ok=True)
    name = slugify_job_name(job)
    path = folder / f"{name}.json"
    write_json(path, job)
    return path


def append_log(path: Path, heading: str, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [f"## {heading}", "", *lines, ""]
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    path.write_text(existing.rstrip() + "\n\n" + "\n".join(payload), encoding="utf-8")


# === ENHANCEMENT 1 & 2: Error tracking with screenshots and HTML dumps ===

async def capture_screenshot_on_error(page: Any, job_id: str, error_type: str) -> Path | None:
    """Capture screenshot when error occurs. Save in GENERATED/screenshots/errors/"""
    try:
        from datetime import datetime
        screenshots_dir = GENERATED_DIR / "screenshots" / "errors"
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{job_id}_{error_type}.png"
        path = screenshots_dir / filename
        await page.screenshot(path=str(path), full_page=False)
        return path
    except Exception as e:
        print(f"[SCREENSHOT_ERROR] Failed to capture screenshot: {e}")
        return None


async def capture_html_dump_on_error(page: Any, job_id: str, error_type: str = "parsing_failure") -> Path | None:
    """Capture raw HTML when parsing fails. Save in GENERATED/html_dumps/"""
    try:
        from datetime import datetime
        html_dir = GENERATED_DIR / "html_dumps"
        html_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{job_id}_{error_type}.html"
        path = html_dir / filename
        html_content = await page.content()
        path.write_text(html_content, encoding="utf-8")
        return path
    except Exception as e:
        print(f"[HTML_DUMP_ERROR] Failed to capture HTML: {e}")
        return None


def log_scraper_event(event_type: str, job_id: str, details: dict[str, Any]) -> None:
    """Log scraper events with structured format [SCRAPER]"""
    log_path = GENERATED_DIR.parent / "LOGS" / "automation_events.md"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    log_line = f"[{timestamp}] [SCRAPER] {event_type}: {job_id} | {json.dumps(details, ensure_ascii=False)}"
    append_log(log_path, f"Scraper Events {datetime.now().strftime('%Y-%m-%d')}", [log_line])


def log_scoring_event(event_type: str, job_id: str, score: int, details: dict[str, Any]) -> None:
    """Log scoring events with structured format [SCORING]"""
    log_path = GENERATED_DIR.parent / "LOGS" / "scoring_events.md"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    log_line = f"[{timestamp}] [SCORING] {event_type}: {job_id} | Score: {score} | {json.dumps(details, ensure_ascii=False)}"
    append_log(log_path, f"Scoring Events {datetime.now().strftime('%Y-%m-%d')}", [log_line])


def log_retry_event(job_id: str, attempt: int, reason: str, details: dict[str, Any]) -> None:
    """Log retry attempts with structured format [RETRY]"""
    log_path = GENERATED_DIR.parent / "LOGS" / "retry_events.md"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    log_line = f"[{timestamp}] [RETRY] Attempt #{attempt}: {job_id} | Reason: {reason} | {json.dumps(details, ensure_ascii=False)}"
    append_log(log_path, f"Retry Events {datetime.now().strftime('%Y-%m-%d')}", [log_line])


# === ENHANCEMENT 3: Retry configuration ===

def should_retry_job(confidence: int, description_length: int, is_generic_title: bool, is_unknown_company: bool) -> bool:
    """Determine if a job should be retried based on quality signals"""
    # Retry ONLY if:
    # - confidence < 60 (description might be missing/incomplete)
    # - description very short but title/company good
    # - metadata generic but confidence not too low
    if confidence < 50:  # Very low confidence - retry once
        return True
    if description_length < 100 and confidence < 65 and not (is_generic_title and is_unknown_company):
        return True
    if is_generic_title and is_unknown_company and confidence < 40:
        return True
    return False


def get_retry_delay(attempt: int, base_ms: int = 2000) -> int:
    """Calculate retry delay with jitter to avoid infinite loops"""
    if attempt > 2:  # Maximum 2 retries
        return 0
    # Exponential backoff with jitter: (2000 * 2^attempt) + random(0-2000)
    delay = base_ms * (2 ** attempt) + random.randint(0, 2000)
    return min(delay, 30000)  # Cap at 30 seconds


# === ENHANCEMENT 4 & 11: Professional logging support ===

class StructuredLogger:
    """Structured logger with prefixes for different components"""

    @staticmethod
    def log(component: str, level: str, message: str, **kwargs: Any) -> None:
        """Log with component prefix and optional structured data"""
        log_path = GENERATED_DIR.parent / "LOGS" / f"{component.lower()}_log.md"
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        structured_data = json.dumps(kwargs, ensure_ascii=False) if kwargs else ""
        log_line = f"[{timestamp}] [{component.upper()}] [{level}] {message} {structured_data}".strip()

        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [log_line]
        existing = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        log_path.write_text(existing.rstrip() + "\n" + "\n".join(payload) if existing else "\n".join(payload), encoding="utf-8")

    @staticmethod
    def scraper(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("SCRAPER", "INFO", message, **kwargs)

    @staticmethod
    def scoring(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("SCORING", "INFO", message, **kwargs)

    @staticmethod
    def validation(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("VALIDATION", "INFO", message, **kwargs)

    @staticmethod
    def retry(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("RETRY", "INFO", message, **kwargs)

    @staticmethod
    def prepare(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("PREPARE", "INFO", message, **kwargs)

    @staticmethod
    def playwright(message: str, **kwargs: Any) -> None:
        StructuredLogger.log("PLAYWRIGHT", "INFO", message, **kwargs)
