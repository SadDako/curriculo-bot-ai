"""
JobAgent Enhancement Module - High-impact improvements
- Score Explainability
- Resume Variants
- Intelligent Blacklist Detection
- Priority System
- Auto Cleanup Routine
- Human Warmup
"""

from __future__ import annotations

import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from utils import read_json, write_json, utc_now, normalize_signal, term_in_text


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GENERATED_DIR = PROJECT_ROOT / "GENERATED"
DATA_DIR = PROJECT_ROOT / "DATA"


# ===== ENHANCEMENT 4: Score Explainability =====

def render_score_explanation(analysis: dict[str, Any]) -> str:
    """Render detailed score explanation showing all bonuses and penalties"""
    breakdown = analysis.get("score_breakdown", {})
    penalties = analysis.get("score_penalties", {})

    lines = ["## Explicação detalhada do Score", ""]

    # Show all bonuses
    lines.append("### Bônus (Pontos positivos)")
    bonus_total = 0
    for key, value in breakdown.items():
        if value > 0:
            readable_key = key.replace("_", " ").title()
            lines.append(f"- {readable_key}: +{value}")
            bonus_total += value
    lines.append(f"**Total de Bônus: {bonus_total}**")
    lines.append("")

    # Show all penalties
    lines.append("### Penalidades (Riscos identificados)")
    penalty_total = 0
    active_penalties = {k: v for k, v in penalties.items() if v != 0}
    if active_penalties:
        for key, value in active_penalties.items():
            if value < 0:
                readable_key = key.replace("_", " ").title()
                lines.append(f"- {readable_key}: {value}")
                penalty_total += value
        lines.append(f"**Total de Penalidades: {penalty_total}**")
    else:
        lines.append("- Nenhuma penalidade aplicada")
    lines.append("")

    # Final calculation
    lines.append(f"### Cálculo Final")
    lines.append(f"- Bônus Total: +{bonus_total}")
    lines.append(f"- Penalidades Total: {penalty_total}")
    lines.append(f"- **Score Final: {bonus_total + penalty_total} → Ajustado para {analysis.get('score', 0)}**")
    lines.append("")

    # Decision rationale
    lines.append("### Motivo da Decisão")
    score = analysis.get("score", 0)
    decision = analysis.get("decision", "unknown")

    if decision == "invalid":
        reasons = analysis.get("validation_reasons", [])
        lines.append(f"**Rejeição**: Dados insuficientes ou problemáticos.")
        if reasons:
            lines.append("Razões:")
            for reason in reasons:
                lines.append(f"  - {reason}")
    elif decision == "reject":
        blacklist_hits = any(r.startswith("blacklist") or "penalidade" in r.lower()
                           for r in analysis.get("risks", []))
        if blacklist_hits:
            lines.append(f"**Rejeição**: Empresa ou vaga está na blacklist ou contém termos suspeitos.")
        else:
            lines.append(f"**Rejeição**: Score {score} está abaixo do mínimo para o perfil (< 38)")
    elif decision == "review":
        lines.append(f"**Revisão Manual**: Score {score} requer análise humana antes de continuar.")
        if score < 55:
            lines.append("  - Dados incompletos ou pouco claros")
    elif decision == "save":
        lines.append(f"**Salvar**: Score {score} indica potencial para revisão posterior.")
        if score >= 58:
            lines.append("  - Boa compatibilidade com experiência e objetivos")
    elif decision == "apply":
        lines.append(f"**Aplicar**: Score {score} indica excelente compatibilidade.")
        if score >= 78:
            lines.append("  - Aderência forte com skills, áreas-alvo e senioridade")
        elif score >= 58:
            lines.append("  - Boa compatibilidade com foco em aprendizado")

    return "\n".join(lines)


# ===== ENHANCEMENT 5: Resume Variants Strategy =====

RESUME_VARIANTS = {
    "backend": {
        "priority_skills": ["python", "c#", "apis", "sql", "git"],
        "priority_areas": ["backend", "automacao", "integracoes"],
        "keywords": ["api", "rest", "banco de dados", "arquitetura", "microserviços"],
        "file": "RESUMES/backend_resume.md",
        "summary": "Especializado em desenvolvimento backend, APIs e arquitetura de sistemas"
    },
    "fullstack": {
        "priority_skills": ["javascript", "python", "sql", "apis", "git"],
        "priority_areas": ["fullstack", "backend", "automacao"],
        "keywords": ["frontend", "backend", "react", "vue", "banco de dados"],
        "file": "RESUMES/fullstack_resume.md",
        "summary": "Desenvolvedor fullstack com foco em frontend moderno e backend robusto"
    },
    "automation": {
        "priority_skills": ["python", "playwright", "automacao", "sql", "linux"],
        "priority_areas": ["automacao", "ia aplicada", "integracao"],
        "keywords": ["automação", "rpa", "scripts", "web scraping", "integração"],
        "file": "RESUMES/automation_resume.md",
        "summary": "Especializado em automação de processos, RPA e integração de sistemas"
    },
}


def choose_resume_variant(analysis: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    """
    Automatically choose the best resume variant based on job analysis.
    Returns: (variant_type, file_path, variant_config)
    """
    matched_skills = set(analysis.get("matched_skills", []))
    matched_areas = set(analysis.get("matched_areas", []))

    # Score each variant
    scores = {}
    for variant_name, config in RESUME_VARIANTS.items():
        score = 0
        # Skills match
        skill_matches = len(matched_skills & set(config["priority_skills"]))
        score += skill_matches * 3

        # Areas match
        area_matches = len(matched_areas & set(config["priority_areas"]))
        score += area_matches * 5

        scores[variant_name] = score

    # Choose variant with highest score, default to backend
    best_variant = max(scores, key=scores.get) if scores else "backend"
    config = RESUME_VARIANTS[best_variant]

    return best_variant, config["file"], config


def adapt_resume_keywords(base_resume: str, analysis: dict[str, Any], variant_config: dict[str, Any]) -> str:
    """Adapt resume by prioritizing keywords from job analysis"""
    matched_skills = analysis.get("matched_skills", [])

    # Build keyword priority list
    keywords_section = "\n".join(f"- {skill}" for skill in matched_skills[:8])

    # Replace placeholder skills section
    adapted = base_resume
    if "{{SKILLS}}" in adapted:
        adapted = adapted.replace("{{SKILLS}}", keywords_section)

    # Add summary if needed
    if "{{SUMMARY}}" in adapted:
        adapted = adapted.replace("{{SUMMARY}}", variant_config.get("summary", ""))

    return adapted


# ===== ENHANCEMENT 7: Intelligent Blacklist Detection =====

BLACKLIST_FRAUD_PATTERNS = {
    "course_disguised": [
        r"(?i)curso.*pago|pague.*curso",
        r"(?i)certificacao|certification.*paga",
        r"(?i)bootcamp.*pago",
        r"(?i)treinamento.*obrigatorio.*pago",
    ],
    "mlm": [
        r"(?i)multinivel|pyramid|esquema|rede|afiliado",
        r"(?i)recrute.*equipe|monte.*sua.*equipe",
        r"(?i)comissao.*indireto|ganho.*passivo",
    ],
    "pure_commission": [
        r"(?i)100%.*comiss|comissao.*pura",
        r"(?i)sem.*salario|apenas.*comissao",
        r"(?i)ganho.*ilimitado|potencial.*ilimitado",
    ],
    "suspicious_recruitment": [
        r"(?i)ja|urgencia|rapido|hoje|imediato",
        r"(?i)nao requer.*experiencia|qualquer.*um",
        r"(?i)facil.*dinheiro|riqueza.*rapida",
    ],
    "scam_signals": [
        r"(?i)taxa.*inscricao|pague.*participar",
        r"(?i)kit.*inicial|material.*inicial.*pago",
        r"(?i)garantia.*reembolso.*condicional",
    ]
}


def detect_fraud_signals(job_text: str) -> dict[str, list[str]]:
    """Detect suspicious job patterns indicating fraud or exploitation"""
    normalized_text = normalize_signal(job_text)
    detected = {}

    for fraud_type, patterns in BLACKLIST_FRAUD_PATTERNS.items():
        matches = []
        for pattern in patterns:
            if re.search(pattern, normalized_text):
                matches.append(pattern[:50])  # Store pattern sample
        if matches:
            detected[fraud_type] = matches

    return detected


def assess_blacklist_risk(analysis: dict[str, Any]) -> tuple[int, list[str], list[str]]:
    """
    Assess blacklist risk (0-100) and return risk level with explanations
    Returns: (risk_score, warnings, recommendations)
    """
    text = f"{analysis.get('title', '')}\n{analysis.get('company', '')}\n"
    # Assuming description is not directly in analysis, use from original job

    warnings = []
    recommendations = []
    risk_score = 0

    # Check blacklist hits
    blacklist_hits = analysis.get("risks", [])
    if any("blacklist" in str(r).lower() for r in blacklist_hits):
        risk_score += 85
        warnings.append("Empresa/termo está na blacklist pessoal")
        recommendations.append("Não aplicar - empresa tem histórico ruim")

    # Check hard negative terms
    hard_negatives = [r for r in blacklist_hits if any(
        term in str(r).lower() for term in ["comissao", "puro", "pago", "taxa"]
    )]
    if hard_negatives:
        risk_score += 70
        warnings.append(f"Sinais de fraude detectados: {', '.join(hard_negatives[:2])}")
        recommendations.append("Investigar antes de considerar")

    # Check soft negative terms
    soft_negatives = [r for r in blacklist_hits if any(
        term in str(r).lower() for term in ["pressao", "total", "pj"]
    )]
    if soft_negatives:
        risk_score += 30
        warnings.append(f"Alguns riscos detectados: {', '.join(soft_negatives[:2])}")
        recommendations.append("Revisar condições laborais com cuidado")

    return min(risk_score, 100), warnings, recommendations


# ===== ENHANCEMENT 8: Priority System =====

def calculate_priority(score: int, confidence: int, location: str,
                      matched_skills: list[str], company: str) -> str:
    """
    Calculate job priority: HIGH | MEDIUM | LOW
    Based on: score, confidence, remote status, skill match, company quality
    """
    priority_score = 0

    # Score contribution (0-40 points)
    if score >= 85:
        priority_score += 40
    elif score >= 70:
        priority_score += 30
    elif score >= 58:
        priority_score += 15

    # Confidence contribution (0-20 points)
    if confidence >= 90:
        priority_score += 20
    elif confidence >= 70:
        priority_score += 15
    elif confidence >= 50:
        priority_score += 10

    # Location contribution (0-20 points)
    if any(term in location.lower() for term in ["remoto", "remote", "hibrido"]):
        priority_score += 20
    elif location.lower() != "unknown":
        priority_score += 10

    # Skill match contribution (0-15 points)
    if len(matched_skills) >= 5:
        priority_score += 15
    elif len(matched_skills) >= 3:
        priority_score += 10
    elif len(matched_skills) >= 1:
        priority_score += 5

    # Company quality (0-5 points)
    if company.lower() not in ["unknown", ""]:
        priority_score += 5

    # Determine priority based on total score
    if priority_score >= 85:
        return "high"
    elif priority_score >= 50:
        return "medium"
    else:
        return "low"


# ===== ENHANCEMENT 9: Auto Cleanup Routine =====

def cleanup_old_files(days: int = 30, dry_run: bool = True) -> dict[str, Any]:
    """
    Safely clean up old error screenshots, HTML dumps, and invalid reports.
    NEVER deletes: valid jobs, applied applications, resumes, cover letters
    """
    cleanup_report = {
        "timestamp": utc_now(),
        "dry_run": dry_run,
        "deleted_screenshots": 0,
        "deleted_html_dumps": 0,
        "deleted_invalid_reports": 0,
        "preserved_items": 0,
        "errors": []
    }

    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

    # Clean old error screenshots
    try:
        error_screenshots_dir = GENERATED_DIR / "screenshots" / "errors"
        if error_screenshots_dir.exists():
            for screenshot in error_screenshots_dir.glob("*.png"):
                file_mtime = datetime.fromtimestamp(screenshot.stat().st_mtime, tz=timezone.utc)
                if file_mtime < cutoff_date:
                    if not dry_run:
                        screenshot.unlink()
                    cleanup_report["deleted_screenshots"] += 1
    except Exception as e:
        cleanup_report["errors"].append(f"Screenshot cleanup failed: {e}")

    # Clean old HTML dumps
    try:
        html_dumps_dir = GENERATED_DIR / "html_dumps"
        if html_dumps_dir.exists():
            for html_file in html_dumps_dir.glob("*.html"):
                file_mtime = datetime.fromtimestamp(html_file.stat().st_mtime, tz=timezone.utc)
                if file_mtime < cutoff_date:
                    if not dry_run:
                        html_file.unlink()
                    cleanup_report["deleted_html_dumps"] += 1
    except Exception as e:
        cleanup_report["errors"].append(f"HTML dump cleanup failed: {e}")

    # Clean old invalid reports (only reports marked as "invalid" decision)
    try:
        reports_dir = GENERATED_DIR / "reports"
        if reports_dir.exists():
            for report in reports_dir.glob("invalid-*.md"):
                file_mtime = datetime.fromtimestamp(report.stat().st_mtime, tz=timezone.utc)
                if file_mtime < cutoff_date:
                    if not dry_run:
                        report.unlink()
                    cleanup_report["deleted_invalid_reports"] += 1
    except Exception as e:
        cleanup_report["errors"].append(f"Report cleanup failed: {e}")

    return cleanup_report


def cleanup_duplicate_applications(dry_run: bool = True) -> dict[str, Any]:
    """Remove old duplicate entries from applications.json"""
    report = {
        "timestamp": utc_now(),
        "dry_run": dry_run,
        "duplicates_found": 0,
        "duplicates_removed": 0,
    }

    try:
        path = DATA_DIR / "applications.json"
        applications = read_json(path, [])

        if not isinstance(applications, list):
            return report

        # Track seen URLs and keep only most recent
        seen_urls = {}
        items_to_keep = []

        for item in applications:
            url = item.get("url", "")
            if not url:
                items_to_keep.append(item)
                continue

            if url not in seen_urls:
                seen_urls[url] = item
                items_to_keep.append(item)
            else:
                report["duplicates_found"] += 1
                # Keep the one with better quality
                existing = seen_urls[url]
                existing_score = (
                    int(existing.get("confidence_score", 0)),
                    len(existing.get("description", "")),
                )
                new_score = (
                    int(item.get("confidence_score", 0)),
                    len(item.get("description", "")),
                )
                if new_score > existing_score:
                    items_to_keep[-1] = item
                    seen_urls[url] = item
                    report["duplicates_removed"] += 1

        if not dry_run and report["duplicates_removed"] > 0:
            write_json(path, items_to_keep)

        return report
    except Exception as e:
        report["error"] = str(e)
        return report


# ===== ENHANCEMENT 6: Human Warmup for LinkedIn =====

async def linkedin_human_warmup(page: Any, delay_range: tuple[int, int] = (5000, 15000)) -> None:
    """
    Simulate human behavior before scraping:
    - Open LinkedIn feed
    - Scroll slowly and naturally
    - Navigate to Jobs section gradually
    - Wait with random delays
    """
    from utils import human_delay, human_scroll, human_reading_pause, human_mouse_move
    import asyncio

    try:
        # Navigate to LinkedIn home
        await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded", timeout=30000)
        await human_delay(2000, 5000)

        # Read for a bit
        await human_reading_pause(3000, 8000)

        # Scroll through feed naturally
        for _ in range(random.randint(2, 4)):
            await human_scroll(page, steps=random.randint(2, 5))
            await human_delay(1500, 4000)

            # Occasional mouse movements
            if random.random() < 0.3:
                await human_mouse_move(page)

        # Navigate to Jobs section
        await human_delay(delay_range[0], delay_range[1])

        # Look for jobs button/link
        job_links = await page.locator("a[href*='jobs']").all()
        if job_links:
            job_link = random.choice(job_links)
            await job_link.click()
            await human_delay(2000, 5000)
        else:
            # Fallback: navigate directly
            await page.goto("https://www.linkedin.com/jobs/search/", wait_until="domcontentloaded")
            await human_delay(2000, 4000)

        # Final delay before search
        await human_delay(delay_range[0], delay_range[1])

    except Exception as e:
        print(f"Warmup error: {e}")


# ===== ENHANCEMENT 10: Expanded applications.json schema =====

def initialize_application_schema(record: dict[str, Any]) -> dict[str, Any]:
    """
    Ensure application record has all new fields for tracking history and priority
    """
    default_record = {
        # Original fields
        "id": record.get("id", ""),
        "title": record.get("title", ""),
        "company": record.get("company", ""),
        "location": record.get("location", ""),
        "url": record.get("url", ""),
        "source": record.get("source", "manual"),
        "score": record.get("score", 0),
        "decision": record.get("decision", "review"),
        "confidence_score": record.get("confidence_score", 0),

        # NEW: Priority and tracking
        "priority": record.get("priority", "medium"),
        "status": record.get("status", record.get("decision", "review")),

        # NEW: Results tracking
        "result": record.get("result", None),  # applied | rejected | interview | ghosted | approved
        "result_date": record.get("result_date", None),
        "notes": record.get("notes", ""),

        # Timestamps
        "analyzed_at": record.get("analyzed_at", utc_now()),
        "applied_at": record.get("applied_at", None),
        "result_at": record.get("result_at", None),

        # Analysis data
        "matched_skills": record.get("matched_skills", []),
        "matched_areas": record.get("matched_areas", []),
        "risks": record.get("risks", []),

        # Metadata
        "description_hash": record.get("description_hash", ""),
    }

    # Merge with provided record (keep any additional fields)
    return {**default_record, **record}


def update_application_result(url: str, result: str, notes: str = "") -> bool:
    """Update application with actual result outcome"""
    valid_results = ["applied", "rejected", "interview", "ghosted", "approved"]
    if result not in valid_results:
        return False

    path = DATA_DIR / "applications.json"
    applications = read_json(path, [])

    if not isinstance(applications, list):
        return False

    for item in applications:
        if item.get("url") == url:
            item["result"] = result
            item["result_date"] = utc_now()
            item["result_at"] = utc_now()
            if notes:
                item["notes"] = notes
            write_json(path, applications)
            return True

    return False
