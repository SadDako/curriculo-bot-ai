from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dashboard.services.paths import (
    APPLICATIONS_PATH,
    COMPANY_MEMORY_PATH,
    GENERATED_DIR,
    JOBS_DIR,
    LOGS_DIR,
    RESUME_USAGE_PATH,
    ROOT,
    SYSTEM_MEMORY_DIR,
)


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, OSError):
        return default


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def repair_text(value: Any) -> str:
    text = str(value or "")
    if not any(marker in text for marker in ("Ã", "Â", "â", "�")):
        return text.replace("\ufeff", "").strip()
    best = text
    best_score = mojibake_score(text)
    for encoding in ("latin1", "cp1252"):
        try:
            candidate = text.encode(encoding).decode("utf-8")
        except UnicodeError:
            continue
        score = mojibake_score(candidate)
        if score < best_score:
            best = candidate
            best_score = score
    return best.replace("\ufeff", "").strip()


def mojibake_score(value: str) -> int:
    return sum(value.count(marker) for marker in ("Ã", "Â", "â", "�"))


def normalize(value: Any) -> str:
    return re.sub(r"\s+", " ", repair_text(value)).strip().lower()


def stable_id(*parts: str) -> str:
    payload = "|".join(normalize(part) for part in parts if part)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def linkedin_id(url: str) -> str:
    match = re.search(r"/jobs/view/(\d+)", url or "")
    return match.group(1) if match else ""


def parse_date(value: Any) -> datetime | None:
    if not value:
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def rel(path: Path | None) -> str:
    if not path:
        return ""
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def resolve_existing_path(raw: Any) -> Path | None:
    if not raw:
        return None
    path = Path(str(raw))
    if not path.is_absolute():
        path = ROOT / path
    if path.exists():
        return path
    name = path.name
    if not name:
        return None
    for folder in [GENERATED_DIR / "screenshots", GENERATED_DIR / "html_snapshots", GENERATED_DIR / "reports"]:
        candidate = folder / name
        if candidate.exists():
            return candidate
    return None


def index_files() -> dict[str, list[Path]]:
    buckets = {
        "reports": list((GENERATED_DIR / "reports").glob("*.md")),
        "resumes": list((GENERATED_DIR / "resumes").glob("*.md")),
        "covers": list((GENERATED_DIR / "cover_letters").glob("*.md")),
        "answers": list((GENERATED_DIR / "answers").glob("*.md")),
        "screenshots": list((GENERATED_DIR / "screenshots").glob("*.png")),
        "html": list((GENERATED_DIR / "html_snapshots").glob("*.html")),
        "jobs_json": list(JOBS_DIR.glob("**/*.json")),
        "jobs_md": list(JOBS_DIR.glob("**/*.md")),
    }
    return buckets


def find_related_file(files: list[Path], record: dict[str, Any], prefixes: tuple[str, ...] = ()) -> Path | None:
    tokens = [record.get("id", ""), linkedin_id(record.get("url", ""))]
    tokens.extend(re.findall(r"[a-f0-9]{8,16}", str(record.get("description_hash", ""))))
    tokens = [token for token in tokens if token]
    for token in tokens:
        for path in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True):
            if token.lower() in path.name.lower() and (not prefixes or path.name.startswith(prefixes)):
                return path
    title = normalize(record.get("title", ""))
    company = normalize(record.get("company", ""))
    title_words = [word for word in re.split(r"[^a-z0-9]+", title) if len(word) >= 4][:3]
    company_words = [word for word in re.split(r"[^a-z0-9]+", company) if len(word) >= 4][:2]
    for path in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True):
        name = normalize(path.stem)
        if title_words and all(word in name for word in title_words[:2]):
            return path
        if company_words and all(word in name for word in company_words[:1]) and title_words and title_words[0] in name:
            return path
    if files and files[0].suffix.lower() == ".md":
        url = normalize(record.get("url", ""))
        title = normalize(record.get("title", ""))
        company = normalize(record.get("company", ""))
        for path in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True):
            if prefixes and not path.name.startswith(prefixes):
                continue
            try:
                content = normalize(path.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
            if url and url in content:
                return path
            if title and company and title in content and company in content:
                return path
    return None


def load_resume_usage() -> dict[str, dict[str, Any]]:
    payload = read_json(RESUME_USAGE_PATH, {"usage": []})
    usage = payload.get("usage", []) if isinstance(payload, dict) else []
    latest: dict[str, dict[str, Any]] = {}
    for item in usage:
        job_id = str(item.get("job_id") or "")
        if not job_id:
            continue
        current = latest.get(job_id)
        if current is None or str(item.get("date", "")) > str(current.get("date", "")):
            latest[job_id] = item
    return latest


def salary_text(record: dict[str, Any]) -> str:
    salary = record.get("salary_estimation") if isinstance(record.get("salary_estimation"), dict) else {}
    low = salary.get("estimated_salary_min") or record.get("estimated_salary_min")
    high = salary.get("estimated_salary_max") or record.get("estimated_salary_max")
    currency = salary.get("estimated_currency") or record.get("estimated_currency") or "BRL"
    confidence = salary.get("salary_confidence") or record.get("salary_confidence")
    if low and high:
        prefix = "R$" if currency == "BRL" else currency
        suffix = f" · {confidence}%" if confidence else ""
        return f"{prefix} {int(low):,} - {prefix} {int(high):,}{suffix}".replace(",", ".")
    if record.get("salary"):
        return repair_text(record.get("salary"))
    return "Não estimada"


def stack_values(record: dict[str, Any]) -> list[str]:
    stack = record.get("stack_detection")
    values: list[str] = []
    if isinstance(stack, dict):
        for category in ["languages", "frameworks", "cloud", "database", "frontend", "backend", "automation", "ai", "devops"]:
            values.extend(repair_text(item) for item in stack.get(category, []) if item)
    values.extend(repair_text(item) for item in record.get("matched_skills", []) if item)
    return sorted(dict.fromkeys(values))


def seniority_value(record: dict[str, Any]) -> str:
    seniority = record.get("seniority")
    if isinstance(seniority, dict):
        return repair_text(seniority.get("level") or "unknown")
    return repair_text(seniority or "unknown")


def infer_description(record: dict[str, Any], job_file: Path | None, report_file: Path | None) -> str:
    if record.get("description"):
        return repair_text(record["description"])
    if job_file and job_file.suffix.lower() == ".json":
        payload = read_json(job_file, {})
        if isinstance(payload, dict) and payload.get("description"):
            return repair_text(payload["description"])
    if report_file and report_file.exists():
        text = repair_text(report_file.read_text(encoding="utf-8", errors="ignore"))
        match = re.search(r"(?is)^## Description\s*(.+?)(?:^## |\Z)", text, flags=re.MULTILINE)
        if match:
            return match.group(1).strip()
    return ""


def load_log_lines(record: dict[str, Any], limit: int = 24) -> list[str]:
    needles = [linkedin_id(record.get("url", "")), record.get("id", ""), record.get("company", ""), record.get("title", "")]
    needles = [normalize(item) for item in needles if item]
    if not needles:
        return []
    lines: list[str] = []
    for log_file in [LOGS_DIR / "automation_events.md", LOGS_DIR / "daily_run.md", SYSTEM_MEMORY_DIR / "daily_log.md"]:
        if not log_file.exists():
            continue
        for line in log_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            normalized = normalize(line)
            if any(needle and needle in normalized for needle in needles[:3]):
                lines.append(repair_text(line))
    return lines[-limit:]


def load_jobs() -> list[dict[str, Any]]:
    records = read_json(APPLICATIONS_PATH, [])
    if not isinstance(records, list):
        records = []
    files = index_files()
    usage_by_id = load_resume_usage()
    jobs: list[dict[str, Any]] = []
    for raw in records:
        record = dict(raw)
        record_id = str(record.get("id") or stable_id(record.get("url", ""), record.get("title", ""), record.get("company", "")))
        record["id"] = record_id
        record["title"] = repair_text(record.get("title") or "Untitled job")
        record["company"] = repair_text(record.get("company") or "Unknown")
        record["decision"] = repair_text(record.get("decision") or record.get("status") or "review").lower()
        record["status"] = repair_text(record.get("status") or record["decision"]).lower()
        record["score"] = int(record.get("score") or 0)
        record["confidence_score"] = int(record.get("confidence_score") or 0)
        record["priority"] = repair_text(record.get("priority") or infer_priority(record)).lower()
        record["work_model"] = repair_text(record.get("work_model") or record.get("location") or "não informado")
        record["contract_type"] = repair_text(record.get("contract_type") or (record.get("salary_estimation") or {}).get("contract_type") or "unknown")
        record["seniority_value"] = seniority_value(record)
        record["salary_text"] = salary_text(record)
        record["stack_values"] = stack_values(record)
        record["stack_main"] = ", ".join(record["stack_values"][:5]) if record["stack_values"] else "Não detectada"
        record["linkedin_id"] = linkedin_id(record.get("url", ""))
        record["is_remote"] = "remot" in normalize(record.get("work_model", "")) or "home office" in normalize(record.get("location", ""))
        record["card_tags"] = card_tags(record)
        labels = {tag["label"] for tag in record["card_tags"]}
        record["has_ghost"] = "Ghost job" in labels
        record["is_stale"] = "Stale" in labels

        report = find_related_file(files["reports"], record, ("apply-", "save-", "review-", "reject-", "invalid-"))
        job_file = find_related_file(files["jobs_json"], record) or find_related_file(files["jobs_md"], record)
        screenshot = resolve_existing_path(record.get("screenshot")) or find_related_file(files["screenshots"], record)
        html = resolve_existing_path(record.get("html_snapshot")) or find_related_file(files["html"], record)
        usage = usage_by_id.get(record_id, {})
        resume = resolve_existing_path(usage.get("resume_path")) or find_related_file(files["resumes"], record, ("resume-",))
        cover = resolve_existing_path(usage.get("cover_letter_path")) or find_related_file(files["covers"], record, ("cover-",))
        answers = None
        if resume:
            answers = GENERATED_DIR / "answers" / resume.name.replace("resume-", "answers-")
            if not answers.exists():
                answers = None
        answers = answers or find_related_file(files["answers"], record, ("answers-",))

        record["paths"] = {
            "report": rel(report),
            "job": rel(job_file),
            "screenshot": rel(screenshot),
            "html": rel(html),
            "resume": rel(resume),
            "cover": rel(cover),
            "answers": rel(answers),
        }
        record["description"] = infer_description(record, job_file, report)
        record["logs"] = load_log_lines(record)
        record["timeline"] = build_timeline(record, usage, report, resume, cover, answers)
        jobs.append(record)
    return sorted(jobs, key=lambda item: (item.get("score", 0), item.get("confidence_score", 0)), reverse=True)


def card_tags(record: dict[str, Any]) -> list[dict[str, str]]:
    tags: list[dict[str, str]] = []
    score = int(record.get("score") or 0)
    confidence = int(record.get("confidence_score") or 0)
    risks = [normalize(item) for item in record.get("risks", [])]
    flags = []
    risk_analysis = record.get("risk_analysis")
    if isinstance(risk_analysis, dict):
        flags = [normalize(item) for item in risk_analysis.get("flags", [])]
    if "remot" in normalize(record.get("work_model", "")) or "home office" in normalize(record.get("location", "")):
        tags.append({"label": "Remoto", "tone": "blue"})
    if record.get("contract_type") and normalize(record.get("contract_type")) != "unknown":
        tags.append({"label": repair_text(record["contract_type"]), "tone": "neutral"})
    if record.get("seniority_value") and normalize(record.get("seniority_value")) != "unknown":
        tags.append({"label": repair_text(record["seniority_value"]), "tone": "neutral"})
    if score >= 85 and confidence >= 70:
        tags.append({"label": "Hot", "tone": "green"})
    elif score >= 75:
        tags.append({"label": "High match", "tone": "green"})
    if any("inactive" in item for item in flags) or any("desativada" in item for item in risks):
        tags.append({"label": "Stale", "tone": "red"})
    if any("generic" in item for item in flags) or any("vaga/generica" in item for item in risks):
        tags.append({"label": "Ghost job", "tone": "amber"})
    return tags[:6]


def infer_priority(record: dict[str, Any]) -> str:
    score = int(record.get("score") or 0)
    confidence = int(record.get("confidence_score") or 0)
    if score >= 78 and confidence >= 70:
        return "high"
    if score >= 58:
        return "medium"
    return "low"


def build_timeline(record: dict[str, Any], usage: dict[str, Any], report: Path | None, resume: Path | None, cover: Path | None, answers: Path | None) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    if record.get("captured_at"):
        items.append({"label": "captura", "time": repair_text(record["captured_at"]), "detail": "vaga salva em JOBS/"})
    if record.get("analyzed_at") or record.get("last_analyzed_at") or report:
        time = repair_text(record.get("analyzed_at") or record.get("last_analyzed_at") or datetime.fromtimestamp(report.stat().st_mtime, timezone.utc).isoformat() if report else "")
        items.append({"label": "análise", "time": time, "detail": f"score {record.get('score', 0)} · {record.get('decision', 'review')}"})
    if resume:
        items.append({"label": "geração resume", "time": repair_text(usage.get("date") or datetime.fromtimestamp(resume.stat().st_mtime, timezone.utc).isoformat()), "detail": rel(resume)})
    if cover or answers:
        items.append({"label": "preparação", "time": repair_text(usage.get("date") or ""), "detail": "cover letter e respostas geradas"})
    if record.get("last_analyzed_at"):
        items.append({"label": "updates", "time": repair_text(record["last_analyzed_at"]), "detail": f"status atual: {record.get('status', record.get('decision'))}"})
    return items


def filtered_jobs(filters: dict[str, str]) -> list[dict[str, Any]]:
    jobs = load_jobs()
    min_score = int(filters.get("min_score") or 0)
    stack = normalize(filters.get("stack", ""))
    contract = normalize(filters.get("contract", ""))
    seniority = normalize(filters.get("seniority", ""))
    priority = normalize(filters.get("priority", ""))
    remote = filters.get("remote") == "on"
    apply_only = filters.get("apply_only") == "on"
    result = []
    for job in jobs:
        if int(job.get("score") or 0) < min_score:
            continue
        if remote and "remot" not in normalize(job.get("work_model", "")) and "home office" not in normalize(job.get("location", "")):
            continue
        if apply_only and job.get("decision") != "apply":
            continue
        if stack and stack not in normalize(" ".join(job.get("stack_values", []))):
            continue
        if contract and contract != normalize(job.get("contract_type", "")):
            continue
        if seniority and seniority != normalize(job.get("seniority_value", "")):
            continue
        if priority and priority != normalize(job.get("priority", "")):
            continue
        result.append(job)
    return result


def analytics(jobs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    jobs = jobs if jobs is not None else load_jobs()
    total = len(jobs)
    decisions = Counter(job.get("decision", "review") for job in jobs)
    stacks = Counter()
    companies = Counter()
    score_buckets = Counter()
    today = datetime.now().date()
    today_jobs = 0
    for job in jobs:
        stacks.update(job.get("stack_values", [])[:8])
        companies.update([job.get("company", "Unknown")])
        score = int(job.get("score") or 0)
        bucket = f"{score // 20 * 20}-{min(score // 20 * 20 + 19, 100)}"
        score_buckets[bucket] += 1
        dt = parse_date(job.get("analyzed_at") or job.get("last_analyzed_at") or job.get("captured_at"))
        if dt and dt.date() == today:
            today_jobs += 1
    scores = [int(job.get("score") or 0) for job in jobs]
    confidences = [int(job.get("confidence_score") or 0) for job in jobs]
    usage = read_json(RESUME_USAGE_PATH, {"usage": []})
    prepared = len(usage.get("usage", [])) if isinstance(usage, dict) else 0
    return {
        "total": total,
        "today_jobs": today_jobs,
        "decisions": decisions,
        "avg_score": round(sum(scores) / len(scores), 1) if scores else 0,
        "avg_confidence": round(sum(confidences) / len(confidences), 1) if confidences else 0,
        "top_stacks": stacks.most_common(10),
        "top_companies": companies.most_common(10),
        "score_distribution": [(bucket, score_buckets.get(bucket, 0)) for bucket in ["0-19", "20-39", "40-59", "60-79", "80-99", "100-100"]],
        "apply_rate": round((decisions.get("apply", 0) / total) * 100, 1) if total else 0,
        "success_rate_manual": round((prepared / total) * 100, 1) if total else 0,
        "prepared": prepared,
    }


def kanban_columns(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    order = [
        ("apply", "APPLY"),
        ("review", "REVIEW"),
        ("save", "SAVE"),
        ("reject", "REJECT"),
    ]
    columns = []
    for key, label in order:
        if key == "reject":
            items = [job for job in jobs if job.get("decision") in {"reject", "invalid"}]
        else:
            items = [job for job in jobs if job.get("decision") == key]
        columns.append({"key": key, "label": label, "jobs": items, "count": len(items)})
    return columns


def focus_candidates() -> list[dict[str, Any]]:
    jobs = load_jobs()
    candidates = [
        job for job in jobs
        if job.get("decision") in {"apply", "save", "review"} and job.get("status") != "applied"
    ]
    return sorted(candidates, key=lambda job: (job.get("decision") == "apply", job.get("score", 0), job.get("confidence_score", 0)), reverse=True)


def artifact_preview(relative_path: str, limit: int = 5000) -> str:
    path = artifact_path(relative_path)
    if path is None:
        return "Arquivo não localizado."
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "Arquivo não pode ser lido."
    text = repair_text(text).strip()
    if len(text) > limit:
        return text[:limit].rstrip() + "\n\n..."
    return text


def get_job(job_id: str) -> dict[str, Any] | None:
    return next((job for job in load_jobs() if job.get("id") == job_id), None)


def update_job_status(job_id: str, status: str) -> bool:
    records = read_json(APPLICATIONS_PATH, [])
    if not isinstance(records, list):
        return False
    changed = False
    now = datetime.now(timezone.utc).isoformat()
    for record in records:
        if str(record.get("id") or "") == job_id:
            record["status"] = status
            record["decision"] = status
            record["manual_status_updated_at"] = now
            changed = True
            break
    if changed:
        write_json(APPLICATIONS_PATH, records)
        append_dashboard_log(job_id, status, now)
    return changed


def append_dashboard_log(job_id: str, status: str, timestamp: str) -> None:
    log_path = LOGS_DIR / "dashboard_events.md"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    line = f"- [{timestamp}] [DASHBOARD] status_update | job_id={job_id} status={status}\n"
    existing = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    log_path.write_text(existing + line, encoding="utf-8")


def artifact_path(relative_path: str) -> Path | None:
    if not relative_path:
        return None
    path = (ROOT / relative_path).resolve()
    try:
        path.relative_to(ROOT)
    except ValueError:
        return None
    return path if path.exists() else None


def company_memory() -> dict[str, Any]:
    return read_json(COMPANY_MEMORY_PATH, {"companies": []})
