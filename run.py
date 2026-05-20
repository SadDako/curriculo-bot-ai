from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
PLAYWRIGHT_DIR = ROOT / "AUTOMATION" / "PLAYWRIGHT"
sys.path.insert(0, str(PLAYWRIGHT_DIR))

from utils import append_log, append_unique_application, read_json, repair_mojibake_text, slugify_job_name, stable_hash, utc_now, write_json  # noqa: E402


PROFILE_SKILLS = ["python", "c#", "javascript", "apis", "api", "sql", "git", "linux", "automacao", "automation", "playwright"]
TECH_KEYWORDS = {
    "python": ["python", "django", "fastapi", "flask"],
    "c#": ["c#", "csharp", ".net", "dotnet", "asp.net"],
    "javascript": ["javascript", "js", "node", "node.js"],
    "apis": ["api", "apis", "rest", "endpoint", "integracao", "integração"],
    "sql": ["sql", "mysql", "postgres", "postgresql", "banco de dados"],
    "git": ["git", "github", "versionamento"],
    "linux": ["linux", "terminal", "shell"],
    "automacao": ["automacao", "automação", "automation", "scripts", "rotinas"],
    "playwright": ["playwright", "selenium", "web scraping", "scraping"],
}
TARGET_AREAS = {
    "backend": ["backend", "back-end", "back end", "api", "apis", "servidor"],
    "automacao": ["automacao", "automação", "automation", "rpa", "scripts"],
    "ia aplicada": ["ia", "ai", "inteligencia artificial", "inteligência artificial", "agentes", "llm"],
    "fullstack": ["fullstack", "full-stack", "front-end e back-end", "frontend e backend"],
    "integracoes": ["integracao", "integração", "integrations", "webhook", "api"],
}
POSITIVE_SENIORITY_TERMS = ["estagio", "estágio", "trainee", "junior", "júnior", "assistente", "aprendiz"]
RISK_SENIORITY_TERMS = ["senior", "sênior", "pleno/senior", "especialista", "tech lead", "lider tecnico", "líder técnico"]
REMOTE_TERMS = ["remote", "remoto", "home office", "hibrido", "híbrido", "hybrid", "brazil", "brasil", "latam"]
QUALITY_TERMS = ["mentoria", "aprendizado", "treinamento", "produto", "time", "squad", "processo seletivo"]
NEGATIVE_TERMS = [
    "5 anos",
    "6 anos",
    "7 anos",
    "8 anos",
    "100% comission",
    "comissao pura",
    "comissão pura",
    "sem remuneracao",
    "sem remuneração",
    "curso pago",
    "taxa",
    "ganhos ilimitados",
]

# Canonical scoring catalogs. They intentionally override the legacy lists
# above because old scraper output can arrive with mojibake such as "JÃºnior";
# matching is normalized by the helper functions below.
TECH_KEYWORDS = {
    "python": ["python", "django", "fastapi", "flask"],
    "c#": ["c#", "csharp", ".net", "dotnet", "asp.net"],
    "javascript": ["javascript", "js", "node", "node.js", "react"],
    "apis": ["api", "apis", "rest", "endpoint", "integracao"],
    "sql": ["sql", "mysql", "postgres", "postgresql", "banco de dados"],
    "git": ["git", "github", "versionamento"],
    "linux": ["linux", "terminal", "shell"],
    "automacao": ["automacao", "automation", "scripts", "rotinas", "rpa"],
    "playwright": ["playwright", "selenium", "web scraping", "scraping"],
}
TARGET_AREAS = {
    "backend": ["backend", "back-end", "back end", "api", "apis", "servidor"],
    "automacao": ["automacao", "automation", "rpa", "scripts"],
    "ia aplicada": ["ia", "ai", "inteligencia artificial", "agentes", "llm"],
    "fullstack": ["fullstack", "full-stack", "front-end e back-end", "frontend e backend"],
    "integracoes": ["integracao", "integrations", "webhook", "api"],
}
POSITIVE_SENIORITY_TERMS = ["estagio", "trainee", "junior", "jr", "assistente", "aprendiz"]
MID_SENIORITY_TERMS = ["pleno", "mid-level", "mid level"]
RISK_SENIORITY_TERMS = ["senior", "sr", "especialista", "tech lead", "lider tecnico", "arquiteto", "principal"]
REMOTE_TERMS = ["remote", "remoto", "home office", "hibrido", "hybrid", "brazil", "brasil", "latam"]
ONSITE_TERMS = ["presencial", "on-site", "onsite"]
QUALITY_TERMS = [
    "mentoria",
    "aprendizado",
    "treinamento",
    "produto",
    "time",
    "squad",
    "processo seletivo",
    "beneficios",
    "responsabilidades",
    "requisitos",
]
HARD_NEGATIVE_TERMS = [
    "100% comission",
    "comissao pura",
    "sem remuneracao",
    "curso pago",
    "taxa de inscricao",
    "pague para",
]
SOFT_NEGATIVE_TERMS = [
    "ganhos ilimitados",
    "alta pressao",
    "disponibilidade total",
    "pj obrigatorio",
]
CORE_GAP_TERMS = ["java", "php", "kotlin", "ruby", "go", "angular", "swift"]
GENERIC_JOB_TITLES = {"linkedin job", "untitled job", "vaga linkedin", "job"}
UNKNOWN_VALUES = {"", "unknown", "nao informado", "n/a", "none"}
BROKEN_DESCRIPTION_TERMS = {"", "sobre a vaga", "requirements:", "salary:", "seniority:"}

STACK_CATALOGS = {
    "languages": {
        "Python": ["python"],
        "C#": ["c#", "csharp"],
        "JavaScript": ["javascript", "js"],
        "TypeScript": ["typescript", "ts"],
        "Java": ["java"],
        "PHP": ["php"],
        "Go": ["golang", "go"],
        "Kotlin": ["kotlin"],
        "Ruby": ["ruby"],
        "SQL": ["sql"],
    },
    "frameworks": {
        "Django": ["django"],
        "FastAPI": ["fastapi"],
        "Flask": ["flask"],
        ".NET": [".net", "dotnet", "asp.net"],
        "Spring": ["spring", "spring boot"],
        "Laravel": ["laravel"],
        "Express": ["express", "express.js"],
        "NestJS": ["nestjs", "nest.js"],
    },
    "cloud": {
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure"],
        "GCP": ["gcp", "google cloud"],
        "Firebase": ["firebase"],
        "Cloudflare": ["cloudflare"],
    },
    "database": {
        "PostgreSQL": ["postgres", "postgresql"],
        "MySQL": ["mysql"],
        "SQL Server": ["sql server"],
        "MongoDB": ["mongodb", "mongo"],
        "Redis": ["redis"],
        "Oracle": ["oracle"],
        "SQLite": ["sqlite"],
    },
    "frontend": {
        "React": ["react", "react.js"],
        "Next.js": ["next.js", "nextjs"],
        "Vue": ["vue", "vue.js"],
        "Angular": ["angular"],
        "HTML": ["html"],
        "CSS": ["css"],
        "Tailwind": ["tailwind"],
        "Bootstrap": ["bootstrap"],
    },
    "backend": {
        "APIs REST": ["api rest", "apis rest", "rest"],
        "GraphQL": ["graphql"],
        "Microservices": ["microservicos", "microservices"],
        "Node.js": ["node", "node.js"],
        "Linux": ["linux"],
        "Integrações": ["integracao", "integracoes", "webhook"],
    },
    "automation": {
        "Playwright": ["playwright"],
        "Selenium": ["selenium"],
        "RPA": ["rpa"],
        "Web scraping": ["web scraping", "scraping"],
        "Scripts": ["scripts", "automacao", "automation"],
    },
    "ai": {
        "IA": ["ia", "ai", "inteligencia artificial"],
        "LLM": ["llm", "large language model"],
        "Agentes": ["agentes", "agents"],
        "Machine Learning": ["machine learning", "ml"],
        "OpenAI": ["openai", "chatgpt"],
    },
    "devops": {
        "Docker": ["docker"],
        "Kubernetes": ["kubernetes", "k8s"],
        "CI/CD": ["ci/cd", "cicd", "pipeline"],
        "GitHub Actions": ["github actions"],
        "Terraform": ["terraform"],
        "Jenkins": ["jenkins"],
        "Git": ["git", "github", "gitlab"],
    },
}

CONTRACT_PATTERNS = {
    "freelancer": ["freelancer", "freela", "autonomo"],
    "contract": ["contract", "contrato temporario", "temporario", "consultor"],
    "PJ": ["pj", "pessoa juridica", "mei", "contratacao pj"],
    "CLT": ["clt", "efetivo", "carteira assinada", "contratacao clt"],
}

INACTIVE_TERMS = [
    "desativada",
    "vaga encerrada",
    "vaga expirada",
    "no longer accepting applications",
    "this job is no longer",
    "job unavailable",
]


@dataclass
class Job:
    title: str
    company: str
    location: str
    url: str
    description: str
    source: str = "manual"

    @property
    def description_hash(self) -> str:
        return stable_hash(self.title, self.company, self.description)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def repair_text(value: str) -> str:
    return repair_mojibake_text(value)


def normalize_signal(value: str) -> str:
    text = repair_text(value)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[\u2010-\u2015]", "-", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_unknown(value: str) -> bool:
    return normalize_signal(value) in UNKNOWN_VALUES


def is_generic_title(value: str) -> bool:
    return normalize_signal(value) in GENERIC_JOB_TITLES


def clean_description(value: str) -> str:
    lines = []
    for line in repair_text(value).splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        if normalize_signal(cleaned) in BROKEN_DESCRIPTION_TERMS:
            continue
        lines.append(cleaned)
    return "\n".join(lines).strip()


def infer_title_from_description(description: str) -> str:
    for pattern in [
        r"(?im)^\s*(?:vaga|cargo|posicao|posição)\s*:\s*(.+?)\s*$",
        r"(?im)^\s*#\s+(.+?)\s*$",
    ]:
        match = re.search(pattern, description)
        if match:
            title = repair_text(match.group(1)).strip(" -")
            if 5 <= len(title) <= 140 and not is_generic_title(title):
                return title
    return ""


def infer_company_from_url(company_url: str) -> str:
    if not company_url:
        return ""
    parts = [part for part in urlparse(company_url).path.split("/") if part]
    if len(parts) >= 2 and parts[0].lower() == "company":
        slug = parts[1].replace("-", " ").strip()
        if slug:
            return " ".join(word.capitalize() for word in slug.split())
    return ""


def infer_company_from_description(description: str) -> str:
    patterns = [
        r"(?m)\b(?:A|O)\s+([A-Z][\w&.\- ]{2,50}?)\s+(?:esta|está|busca|ampliando|contrata)\b",
        r"(?im)^\s*empresa\s*:\s*(.+?)\s*$",
    ]
    for pattern in patterns:
        match = re.search(pattern, description)
        if match:
            company = repair_text(match.group(1)).strip(" .,-")
            if 2 <= len(company) <= 60 and not is_unknown(company):
                return company
    return ""


def infer_location(raw_location: str, description: str, title: str = "") -> str:
    if not is_unknown(raw_location):
        return repair_text(raw_location)
    text = f"{title}\n{description}"
    if any(term_in_text(text, term) for term in ["home office", "remoto", "remote"]):
        return "Remoto"
    if any(term_in_text(text, term) for term in ["hibrido", "hybrid"]):
        return "Hibrido"
    return "Unknown"


def is_probable_salary(value: str, description: str = "") -> bool:
    salary = normalize_signal(value)
    if not salary:
        return False
    salary_terms = ["salario", "faixa salarial", "remuneracao", "bolsa", "compensacao"]
    if any(term_in_text(salary, term) for term in salary_terms):
        return True
    if re.search(r"r\$\s?\d[\d.,]*\s*(?:a|-|ate)\s*r?\$?\s?\d[\d.,]*", salary):
        return True

    context = normalize_signal(description)
    benefit_terms = [
        "vale refeicao",
        "vale alimentacao",
        "auxilio home office",
        "auxilio creche",
        "cartao caju",
        "beneficios",
    ]
    if any(term_in_text(context, term) for term in benefit_terms):
        return False
    return False


def salary_signal_score(text: str) -> int:
    normalized = normalize_signal(text)
    if re.search(r"(salario|faixa salarial|remuneracao|bolsa|compensacao).{0,80}r\$\s?\d", normalized):
        return 6
    if re.search(r"r\$\s?\d[\d.,]*\s*(?:a|-|ate)\s*r?\$?\s?\d[\d.,]*", normalized):
        return 6
    return 0


def load_job(path: Path) -> Job:
    if path.suffix.lower() == ".json":
        data = read_json(path, {})
        raw_description = data.get("description") or ""
        description_parts = [clean_description(raw_description)]
        if data.get("salary") and is_probable_salary(data.get("salary"), raw_description):
            description_parts.append(f"Salary: {repair_text(data.get('salary'))}")
        if data.get("seniority"):
            description_parts.append(f"Seniority: {repair_text(data.get('seniority'))}")
        requirements = data.get("requirements", [])
        if isinstance(requirements, list):
            requirement_text = "\n".join(repair_text(item) for item in requirements if repair_text(item))
            if requirement_text:
                description_parts.extend(["Requirements:", requirement_text])
        description = "\n".join(part for part in description_parts if part).strip()
        title = repair_text(data.get("title") or "Untitled job")
        if is_generic_title(title):
            title = infer_title_from_description(description) or title
        company = repair_text(data.get("company") or "Unknown")
        if is_unknown(company):
            company = (
                infer_company_from_url(data.get("company_url") or "")
                or infer_company_from_description(description)
                or "Unknown"
            )
        location = infer_location(repair_text(data.get("location") or "Unknown"), description, title)
        return Job(
            title=title,
            company=company,
            location=location,
            url=repair_text(data.get("url") or ""),
            description=description,
            source=repair_text(data.get("source") or "json"),
        )

    text = repair_text(read_text(path))
    fields = {
        "title": path.stem,
        "company": "Unknown",
        "location": "Unknown",
        "url": "",
    }
    for line in text.splitlines():
        lower = normalize_signal(line)
        if line.startswith("# "):
            heading = repair_text(line[2:].strip())
            if normalize_signal(heading) not in {"vaga", "analise da vaga"}:
                fields["title"] = heading
        elif lower.startswith("titulo:") or lower.startswith("vaga:"):
            fields["title"] = repair_text(line.split(":", 1)[1].strip())
        elif lower.startswith("company:") or lower.startswith("empresa:"):
            fields["company"] = repair_text(line.split(":", 1)[1].strip())
        elif lower.startswith("location:") or lower.startswith("localizacao:") or lower.startswith("local:"):
            fields["location"] = repair_text(line.split(":", 1)[1].strip())
        elif lower.startswith("url:"):
            fields["url"] = repair_text(line.split(":", 1)[1].strip())
    description = text
    marker = re.search(r"^##\s+description\s*$", text, flags=re.IGNORECASE | re.MULTILINE)
    if marker:
        description = text[marker.end():].strip()
    description = clean_description(description)
    if is_generic_title(fields["title"]):
        fields["title"] = infer_title_from_description(description) or fields["title"]
    if is_unknown(fields["company"]):
        fields["company"] = infer_company_from_description(description) or "Unknown"
    fields["location"] = infer_location(fields["location"], description, fields["title"])
    return Job(**fields, description=description, source="markdown")


def load_blacklist_terms() -> list[str]:
    data = read_json(ROOT / "DATA" / "blacklist.json", {})
    terms = data.get("terms", []) if isinstance(data, dict) else []
    profile_terms = []
    blacklist_md = ROOT / "PROFILE" / "BLACKLIST.md"
    if blacklist_md.exists():
        profile_terms = re.findall(r"^- (.+)$", read_text(blacklist_md), flags=re.MULTILINE)
    return [term.lower() for term in [*terms, *profile_terms] if term]


def term_in_text(text: str, term: str) -> bool:
    normalized_text = normalize_signal(text)
    normalized_term = normalize_signal(term)
    if not normalized_term:
        return False
    escaped = re.escape(normalized_term)
    return re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", normalized_text) is not None


def find_terms(text: str, catalog: dict[str, list[str]]) -> list[str]:
    return sorted({
        label
        for label, variants in catalog.items()
        if any(term_in_text(text, variant) for variant in variants)
    })


def flatten_stack(stack: dict[str, list[str]]) -> list[str]:
    items: list[str] = []
    for values in stack.values():
        items.extend(values)
    return sorted(set(items))


def detect_stack(text: str) -> dict[str, list[str]]:
    return {
        category: find_terms(text, catalog)
        for category, catalog in STACK_CATALOGS.items()
    }


def detect_contract_type(text: str) -> str:
    for contract_type, terms in CONTRACT_PATTERNS.items():
        if any(term_in_text(text, term) for term in terms):
            return contract_type
    return "unknown"


def detect_work_model(job: Job) -> str:
    text = f"{job.title}\n{job.location}\n{job.description}"
    if any(term_in_text(text, term) for term in ["remoto", "remote", "home office", "100% home office"]):
        return "remoto"
    if any(term_in_text(text, term) for term in ["hibrido", "hybrid"]):
        return "hibrido"
    if any(term_in_text(text, term) for term in ["presencial", "onsite", "on-site"]):
        return "presencial"
    return "nao informado"


def parse_money_value(raw: str) -> int:
    value = re.sub(r"[^\d,.]", "", raw)
    if not value:
        return 0
    if "," in value and "." in value:
        value = value.replace(".", "").split(",", 1)[0]
    elif "," in value:
        value = value.split(",", 1)[0]
    elif "." in value:
        parts = value.split(".")
        value = "".join(parts) if len(parts[-1]) == 3 else parts[0]
    try:
        number = int(value)
    except ValueError:
        return 0
    if 10 <= number <= 200:
        return number * 1000
    return number


def extract_explicit_salary(text: str) -> tuple[int, int, str] | None:
    normalized = normalize_signal(text)
    currency = "BRL"
    if re.search(r"\b(?:usd|us\$|\$)\s?\d", normalized):
        currency = "USD"
    salary_context = r"(salario|faixa salarial|remuneracao|pretensao|compensacao|pagamento|contrato|bolsa)"
    patterns = [
        rf"{salary_context}.{{0,90}}r\$\s?([\d.,]+)\s*(?:a|-|ate|e)\s*(?:r\$)?\s?([\d.,]+)",
        rf"r\$\s?([\d.,]+)\s*(?:a|-|ate|e)\s*(?:r\$)?\s?([\d.,]+).{{0,50}}{salary_context}",
        rf"{salary_context}.{{0,60}}r\$\s?([\d.,]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, normalized)
        if not match:
            continue
        groups = [g for g in match.groups() if g and not re.search(r"[a-z]", g)]
        values = [parse_money_value(group) for group in groups]
        values = [value for value in values if value >= 800]
        if not values:
            continue
        if len(values) == 1:
            low = values[0]
            high = int(low * 1.2)
        else:
            low, high = min(values[:2]), max(values[:2])
        return low, high, currency
    return None


def estimate_salary(job: Job, seniority: dict[str, Any], stack: dict[str, list[str]], contract_type: str, work_model: str) -> dict[str, Any]:
    text = f"{job.title}\n{job.company}\n{job.location}\n{job.description}"
    explicit = extract_explicit_salary(text)
    if explicit:
        low, high, currency = explicit
        return {
            "contract_type": contract_type,
            "estimated_salary_min": low,
            "estimated_salary_max": high,
            "estimated_currency": currency,
            "salary_confidence": 90,
            "salary_basis": "explicit_salary_text",
        }

    level = seniority.get("level", "unknown")
    base_ranges = {
        "entry": (3000, 5500),
        "mid": (6000, 10000),
        "senior": (11000, 18000),
        "unknown": (4500, 8500),
    }
    low, high = base_ranges.get(level, base_ranges["unknown"])

    stack_items = set(flatten_stack(stack))
    multiplier = 1.0
    if stack_items & {"AWS", "Azure", "GCP", "Kubernetes", "Terraform", "IA", "LLM", "Agentes"}:
        multiplier += 0.12
    if stack_items & {"C#", ".NET", "Java", "Spring", "Python", "FastAPI", "React", "TypeScript"}:
        multiplier += 0.08
    if {"frontend", "backend"} <= {category for category, values in stack.items() if values}:
        multiplier += 0.05

    company_signal = normalize_signal(job.company)
    if any(term in company_signal for term in ["nubank", "mercado livre", "ifood", "stone", "picpay", "banco", "fintech"]):
        multiplier += 0.12
    if "startup" in normalize_signal(text):
        multiplier -= 0.04

    location = normalize_signal(f"{job.location}\n{work_model}")
    if any(term in location for term in ["sao paulo", "sp", "remoto", "remote"]):
        multiplier += 0.08
    elif any(term in location for term in ["interior", "presencial"]):
        multiplier -= 0.05

    if contract_type == "PJ":
        multiplier += 0.35
    elif contract_type in {"freelancer", "contract"}:
        multiplier += 0.45

    estimated_min = int(round((low * multiplier) / 100.0) * 100)
    estimated_max = int(round((high * multiplier) / 100.0) * 100)
    confidence = 35
    if level != "unknown":
        confidence += 15
    if stack_items:
        confidence += min(len(stack_items) * 3, 18)
    if contract_type != "unknown":
        confidence += 10
    if work_model != "nao informado":
        confidence += 7

    return {
        "contract_type": contract_type,
        "estimated_salary_min": estimated_min,
        "estimated_salary_max": max(estimated_min, estimated_max),
        "estimated_currency": "BRL",
        "salary_confidence": max(20, min(confidence, 82)),
        "salary_basis": "local_heuristics",
    }


def salary_range_text(salary: dict[str, Any]) -> str:
    low = salary.get("estimated_salary_min")
    high = salary.get("estimated_salary_max")
    currency = salary.get("estimated_currency") or "BRL"
    confidence = salary.get("salary_confidence", "n/a")
    if not low or not high:
        return "Nao estimada"
    prefix = "R$" if currency == "BRL" else currency
    return f"{prefix} {int(low):,} - {prefix} {int(high):,} ({confidence}% confianca)".replace(",", ".")


def compact_list(values: list[str], empty: str = "Nao identificado") -> str:
    return ", ".join(values) if values else empty


def detect_risk_analysis(job: Job, validation: dict[str, Any], seniority: dict[str, Any], stack: dict[str, list[str]]) -> dict[str, Any]:
    text = f"{job.title}\n{job.company}\n{job.location}\n{job.description}"
    normalized = normalize_signal(text)
    risk_items: list[dict[str, str]] = []

    def add(code: str, label: str, severity: str, evidence: str) -> None:
        if code not in {item["code"] for item in risk_items}:
            risk_items.append({"code": code, "label": label, "severity": severity, "evidence": evidence})

    if not validation.get("valid", True) or is_generic_title(job.title) or len(clean_description(job.description)) < 180:
        add("generic_or_vague", "vaga vaga/generica", "medium", "metadados ou descricao com poucos sinais concretos")
    if is_unknown(job.company) or any(term_in_text(job.company, term) for term in ["confidencial", "empresa parceira", "consultoria confidencial"]):
        add("suspicious_company", "empresa suspeita", "medium", f"empresa informada como {job.company or 'Unknown'}")
    if any(term_in_text(normalized, term) for term in ["comissao", "comission", "100% comission", "ganhos ilimitados"]):
        add("commission", "comissao", "high", "texto menciona comissao ou ganhos variaveis")
    role_domains = {
        "frontend": bool(stack.get("frontend")),
        "backend": bool(stack.get("backend") or stack.get("frameworks")),
        "devops": bool(stack.get("devops") or stack.get("cloud")),
        "data": any(term_in_text(text, term) for term in ["power bi", "data analyst", "engenheiro de dados", "etl"]),
        "qa": any(term_in_text(text, term) for term in ["qa", "testes automatizados", "quality assurance"]),
        "support": any(term_in_text(text, term) for term in ["suporte", "help desk", "infraestrutura"]),
        "mobile": any(term_in_text(text, term) for term in ["android", "ios", "react native", "flutter"]),
    }
    active_domains = [name for name, active in role_domains.items() if active]
    if len(active_domains) >= 4:
        add("multiple_roles", "multiplos papeis", "medium", f"dominios acumulados: {', '.join(active_domains[:6])}")
    title_is_entry = any(term_in_text(job.title, term) for term in POSITIVE_SENIORITY_TERMS)
    if title_is_entry and (seniority.get("years_required", 0) >= 4 or seniority.get("risk_hits")):
        add("seniority_inconsistent", "senioridade inconsistente", "high", "titulo junior com exigencias de nivel pleno/senior")
    tech_count = len(flatten_stack(stack))
    if seniority.get("years_required", 0) >= 6 or tech_count >= 16:
        add("unrealistic_requirements", "requisitos irreais", "high", f"{seniority.get('years_required', 0)} anos exigidos; {tech_count} tecnologias detectadas")
    if any(term_in_text(normalized, term) for term in INACTIVE_TERMS):
        add("inactive_job", "vaga desativada", "high", "texto indica vaga encerrada/desativada")

    severity_rank = {"low": 1, "medium": 2, "high": 3}
    risk_score = min(sum(severity_rank.get(item["severity"], 1) * 12 for item in risk_items), 100)
    return {
        "risk_score": risk_score,
        "flags": [item["code"] for item in risk_items],
        "items": risk_items,
    }


def build_ai_summary(job: Job, stack: dict[str, list[str]], seniority: dict[str, Any], work_model: str) -> list[str]:
    description = clean_description(job.description)
    stack_items = flatten_stack(stack)
    areas = find_terms(f"{job.title}\n{description}", TARGET_AREAS)
    objective_area = compact_list(areas[:2], "desenvolvimento de software")
    responsibilities = []
    for term, label in [
        ("desenvolver", "desenvolvimento e manutencao de solucoes"),
        ("integracao", "integracoes entre sistemas"),
        ("api", "construcao/consumo de APIs"),
        ("deploy", "deploy e acompanhamento em producao"),
        ("suporte", "suporte tecnico e analise de problemas"),
        ("automacao", "automacao de rotinas"),
    ]:
        if term_in_text(description, term):
            responsibilities.append(label)
    if not responsibilities:
        responsibilities.append("entregas tecnicas descritas na vaga")
    return [
        f"Objetivo: atuar em {objective_area} como {job.title}.",
        f"Stack principal: {compact_list(stack_items[:8])}.",
        f"Responsabilidades: {compact_list(responsibilities[:3])}.",
        f"Perfil procurado: senioridade {seniority.get('level', 'unknown')} em modelo {work_model}.",
    ]


def build_match_reasoning(analysis: dict[str, Any]) -> dict[str, Any]:
    positives: list[str] = []
    gaps: list[str] = []
    skills = analysis.get("matched_skills", [])
    areas = analysis.get("matched_areas", [])
    seniority = analysis.get("seniority", {})
    confidence = analysis.get("confidence_score", 0)

    if skills:
        positives.append(f"stack alinhada: {', '.join(skills[:6])}")
    if areas:
        positives.append(f"area alvo detectada: {', '.join(areas[:4])}")
    if seniority.get("level") in {"entry", "mid"}:
        positives.append(f"senioridade compativel: {seniority.get('level')}")
    if analysis.get("work_model") in {"remoto", "hibrido"}:
        positives.append(f"modelo favoravel: {analysis.get('work_model')}")
    if not positives:
        positives.append("ha poucos sinais positivos objetivos no texto capturado")

    if analysis.get("missing_skills"):
        gaps.append(f"lacunas tecnicas: {', '.join(analysis['missing_skills'][:5])}")
    if seniority.get("risk_hits"):
        gaps.append(f"riscos de senioridade: {', '.join(seniority.get('risk_hits', [])[:4])}")
    if confidence < 70:
        gaps.append("confianca reduzida por dados incompletos ou pouco especificos")
    risk_flags = analysis.get("risk_analysis", {}).get("flags", [])
    if risk_flags:
        gaps.append(f"riscos operacionais: {', '.join(risk_flags[:5])}")
    if not gaps:
        gaps.append("nenhum gap critico identificado pelas heuristicas locais")

    explanation = (
        f"Score {analysis.get('score', 0)} calculado por aderencia de stack, area alvo, "
        f"senioridade, modelo de trabalho, qualidade da vaga e penalidades detectadas."
    )
    return {
        "explanation": explanation,
        "positive_points": positives,
        "gaps": gaps,
    }


def calculate_local_priority(score: int, confidence: int, work_model: str, risks: list[str]) -> str:
    if "vaga desativada" in risks or score < 38:
        return "low"
    if score >= 78 and confidence >= 70:
        return "high"
    if score >= 58 and work_model in {"remoto", "hibrido"}:
        return "high"
    if score >= 58:
        return "medium"
    return "low"


def score_count(count: int, points_per_item: int, maximum: int) -> int:
    return min(count * points_per_item, maximum)


def extract_year_requirements(text: str) -> list[int]:
    normalized = normalize_signal(text)
    years: list[int] = []
    patterns = [
        r"(?<![a-z0-9])(\d{1,2})\+?\s*(?:anos|years)\s+(?:de\s+)?(?:experiencia|experience)",
        r"(?:minimo|minima|required|obrigatorio|obrigatoria|necessario|necessaria).{0,30}?(\d{1,2})\+?\s*(?:anos|years)",
        r"(\d{1,2})\+?\s*(?:anos|years).{0,35}?(?:obrigatorio|obrigatoria|required|necessario|necessaria)",
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, normalized):
            try:
                years.append(int(match.group(1)))
            except ValueError:
                continue
    return years


def classify_seniority(job: Job) -> dict[str, Any]:
    title = normalize_signal(job.title)
    text = normalize_signal(f"{job.title}\n{job.description}")
    positive_hits = [term for term in POSITIVE_SENIORITY_TERMS if term_in_text(text, term)]
    mid_hits = [term for term in MID_SENIORITY_TERMS if term_in_text(text, term)]
    title_risks = [term for term in RISK_SENIORITY_TERMS if term_in_text(title, term)]
    text_risks = [
        term for term in RISK_SENIORITY_TERMS
        if term_in_text(text, term) and term not in title_risks
    ]
    years = extract_year_requirements(text)
    max_years = max(years) if years else 0
    risks: list[str] = []
    if title_risks:
        risks.extend(f"senioridade_titulo:{term}" for term in title_risks)
    if max_years >= 5:
        risks.append(f"experiencia_obrigatoria:{max_years}_anos")
    elif max_years >= 4:
        risks.append(f"experiencia_alta:{max_years}_anos")
    elif text_risks and not positive_hits:
        risks.extend(f"senioridade_descricao:{term}" for term in text_risks[:2])

    if positive_hits:
        level = "entry"
        score = 16
    elif mid_hits and not title_risks:
        level = "mid"
        score = 10
    elif title_risks:
        level = "senior"
        score = 0
    else:
        level = "unknown"
        score = 8

    penalty = 0
    if title_risks:
        penalty -= 30
    if max_years >= 5:
        penalty -= 24
    elif max_years >= 4:
        penalty -= 14
    elif text_risks and not positive_hits:
        penalty -= 10

    return {
        "level": level,
        "score": score,
        "positive_hits": sorted(set(positive_hits)),
        "mid_hits": sorted(set(mid_hits)),
        "risk_hits": sorted(set(risks)),
        "years_required": max_years,
        "penalty": penalty,
    }


def job_quality_score(job: Job, text: str, quality_hits: list[str]) -> int:
    description_length = len(clean_description(job.description))
    score = 0
    if description_length >= 1200:
        score += 4
    elif description_length >= 450:
        score += 3
    elif description_length >= 180:
        score += 2
    if len(quality_hits) >= 3:
        score += 3
    elif quality_hits:
        score += 2
    if re.search(r"(?im)^(responsabilidades|requisitos|requirements|qualificacoes|atividades)\b", text):
        score += 1
    return min(score, 8)


def confidence_score(job: Job, matched_skills: list[str], matched_areas: list[str]) -> int:
    description = clean_description(job.description)
    description_length = len(description)
    score = 0
    if description_length >= 800:
        score += 35
    elif description_length >= 300:
        score += 28
    elif description_length >= 120:
        score += 18
    elif description_length >= 40:
        score += 8
    if not is_generic_title(job.title):
        score += 20
    if not is_unknown(job.company):
        score += 15
    if not is_unknown(job.location):
        score += 10
    if job.url:
        score += 5
    if matched_skills:
        score += 8
    if matched_areas:
        score += 5
    if re.search(r"(?im)^(responsabilidades|requisitos|requirements|qualificacoes|atividades)\b", description):
        score += 2
    return max(0, min(score, 100))


def validate_job(job: Job, matched_skills: list[str] | None = None, matched_areas: list[str] | None = None) -> dict[str, Any]:
    matched_skills = matched_skills or []
    matched_areas = matched_areas or []
    description = clean_description(job.description)
    normalized_description = normalize_signal(description)
    reasons: list[str] = []
    if not description or normalized_description in BROKEN_DESCRIPTION_TERMS:
        reasons.append("descricao_ausente_ou_boilerplate")
    elif len(description) < 80 and not matched_skills and not matched_areas:
        reasons.append("descricao_curta_sem_sinais_tecnicos")
    if is_generic_title(job.title) and is_unknown(job.company) and len(description) < 250:
        reasons.append("metadados_genericos_e_descricao_fraca")
    if any(term_in_text(normalized_description, term) for term in ["captcha", "security check", "verificacao de seguranca"]):
        reasons.append("pagina_de_seguranca_ou_login")
    confidence = confidence_score(job, matched_skills, matched_areas)
    return {
        "valid": not reasons,
        "reasons": reasons,
        "confidence_score": confidence,
    }


def job_identity_key(job: Job, fallback: str = "") -> str:
    if job.url:
        return f"url:{normalize_signal(job.url).rstrip('/')}"
    return f"file:{fallback}"


def job_content_key(job: Job) -> str:
    description = clean_description(job.description)
    if len(description) < 400:
        return ""
    return stable_hash(description)


def analysis_quality_key(job: Job, analysis: dict[str, Any], source_name: str = "") -> tuple[int, int, int, int, int, int, int]:
    decision_rank = {"invalid": 0, "reject": 1, "review": 2, "save": 3, "apply": 4}
    source_penalty = 1 if normalize_signal(source_name).startswith("unknown-linkedin-job") else 0
    return (
        1 if analysis.get("valid", True) else 0,
        int(analysis.get("confidence_score", 0)),
        len(clean_description(job.description)),
        1 if not is_generic_title(job.title) else 0,
        1 if not is_unknown(job.company) else 0,
        decision_rank.get(str(analysis.get("decision")), 0),
        -source_penalty,
    )


def build_fit_summary(
    score: int,
    skills: list[str],
    areas: list[str],
    validation: dict[str, Any] | None = None,
    seniority: dict[str, Any] | None = None,
) -> str:
    validation = validation or {"valid": True, "confidence_score": 100, "reasons": []}
    seniority = seniority or {"level": "unknown", "risk_hits": []}
    if not validation.get("valid", True):
        return "Vaga ignorada: dados insuficientes ou pagina quebrada para uma analise confiavel."
    if validation.get("confidence_score", 0) < 55:
        return "Vaga precisa de revisao manual: ha sinais uteis, mas os dados capturados estao incompletos."
    if seniority.get("level") == "senior":
        return "Vaga acima da senioridade alvo; revisar apenas se houver uma ponte junior clara."
    if score >= 78:
        return f"Vaga forte para candidato, com aderencia em {', '.join(skills[:6]) or 'skills centrais'}."
    if score >= 58:
        return f"Vaga aproveitavel para salvar e revisar. Areas: {', '.join(areas) or 'nao claras'}."
    if score >= 38:
        return "Vaga intermediaria; revisar antes de investir tempo em personalizacao."
    return "Vaga fraca, arriscada ou desalinhada com os objetivos atuais."


def build_resume_strategy(analysis: dict[str, Any]) -> str:
    skills = analysis.get("matched_skills", [])
    missing = analysis.get("missing_skills", [])
    if "python" in skills or "c#" in skills or "apis" in skills:
        base = "Usar `RESUMES/backend_resume.md` e priorizar APIs, SQL, automacao e entregas praticas."
    elif "javascript" in skills:
        base = "Usar base fullstack/frontend com JavaScript, APIs e projetos praticos, sem inflar experiencia."
    else:
        base = "Usar curriculo generalista e revisar manualmente antes de personalizar."
    if missing:
        base += f" Tratar lacunas como aprendizado/desejavel, nao como experiencia: {', '.join(missing[:5])}."
    return base


def build_cover_letter_angle(analysis: dict[str, Any]) -> str:
    areas = analysis.get("matched_areas", [])
    skills = analysis.get("matched_skills", [])
    if areas or skills:
        return (
            "Conectar interesse em "
            f"{', '.join(areas[:3] or ['desenvolvimento'])} com base real em "
            f"{', '.join(skills[:5] or PROFILE_SKILLS[:5])}."
        )
    return "Manter carta curta e honesta, focada em aprendizado rapido e organizacao tecnica."


def analyze_job(job: Job) -> dict[str, Any]:
    text = f"{job.title}\n{job.company}\n{job.location}\n{job.description}"
    normalized_text = normalize_signal(text)
    matched_skills = find_terms(text, TECH_KEYWORDS)
    matched_areas = find_terms(text, TARGET_AREAS)
    validation = validate_job(job, matched_skills, matched_areas)
    blacklist_hits = sorted({term for term in load_blacklist_terms() if term and term_in_text(text, term)})
    hard_negative_hits = sorted({term for term in HARD_NEGATIVE_TERMS if term_in_text(text, term)})
    soft_negative_hits = sorted({term for term in SOFT_NEGATIVE_TERMS if term_in_text(text, term)})
    seniority = classify_seniority(job)
    stack_detection = detect_stack(text)
    contract_type = detect_contract_type(text)
    work_model = detect_work_model(job)
    salary_estimation = estimate_salary(job, seniority, stack_detection, contract_type, work_model)
    seniority_hits = seniority["positive_hits"] + seniority["mid_hits"]
    seniority_risks = seniority["risk_hits"]
    remote_hits = sorted({term for term in REMOTE_TERMS if term_in_text(text, term)})
    onsite_hits = sorted({term for term in ONSITE_TERMS if term_in_text(text, term)})
    quality_hits = sorted({term for term in QUALITY_TERMS if term_in_text(text, term)})
    core_gap_hits = sorted({term for term in CORE_GAP_TERMS if term_in_text(text, term) and term not in matched_skills})
    risk_analysis = detect_risk_analysis(job, validation, seniority, stack_detection)

    if remote_hits:
        location_score = 10
    elif onsite_hits:
        location_score = 1
    elif not is_unknown(job.location):
        location_score = 6
    else:
        location_score = 3

    breakdown = {
        "stack": score_count(len(matched_skills), 6, 30),
        "target_area": score_count(len(matched_areas), 6, 18),
        "seniority": seniority["score"],
        "location": location_score,
        "ats_match": score_count(len(set(matched_skills + matched_areas)), 2, 12),
        "job_quality": job_quality_score(job, text, quality_hits),
        "salary": salary_signal_score(text),
    }
    penalties = {
        "blacklist": -60 if blacklist_hits else 0,
        "hard_negative_terms": -60 if hard_negative_hits else 0,
        "seniority_risk": seniority["penalty"],
        "soft_negative_terms": -min(len(soft_negative_hits) * 8, 18),
        "onsite_without_remote": -8 if onsite_hits and not remote_hits else 0,
        "weak_stack": -10 if not matched_skills and not matched_areas else 0,
        "core_stack_gap": -min(len(core_gap_hits) * 4, 12),
        "risk_analysis": -min(int(risk_analysis.get("risk_score", 0)) // 2, 40),
        "inactive_job": -70 if "inactive_job" in risk_analysis.get("flags", []) else 0,
    }

    score = sum(breakdown.values()) + sum(penalties.values())
    if not validation["valid"]:
        score = 0
    elif blacklist_hits or hard_negative_hits:
        score = min(score, 30)
    elif seniority["level"] == "senior":
        score = min(score, 42)
    elif validation["confidence_score"] < 55:
        score = min(score, 58)
    elif validation["confidence_score"] < 70:
        score = min(score, 64)
    elif score > 0 and not matched_skills and matched_areas:
        score = min(score, 52)
    score = max(0, min(score, 100))

    if not validation["valid"]:
        decision = "invalid"
    elif "inactive_job" in risk_analysis.get("flags", []):
        decision = "reject"
    elif blacklist_hits or hard_negative_hits:
        decision = "reject"
    elif seniority["level"] == "senior" and score < 58:
        decision = "reject"
    elif validation["confidence_score"] < 55:
        decision = "review"
    elif validation["confidence_score"] < 70 and score >= 58:
        decision = "save"
    elif score >= 78:
        decision = "apply"
    elif score >= 58:
        decision = "save"
    elif score >= 38:
        decision = "review"
    else:
        decision = "reject"

    missing_skills = sorted({
        skill for skill in ["docker", "aws", "azure", "react", "typescript", "postgresql", "kubernetes", "java", "php"]
        if term_in_text(normalized_text, skill) and skill not in matched_skills
    })
    ats_keywords = sorted(set(matched_skills + matched_areas + seniority_hits + remote_hits))
    enriched_risks = [item["label"] for item in risk_analysis.get("items", [])]
    risks = blacklist_hits + hard_negative_hits + soft_negative_hits + seniority_risks + validation["reasons"] + enriched_risks

    result = {
        "id": stable_hash(job.url, job.title, job.company, job.description),
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "url": job.url,
        "source": job.source,
        "score": score,
        "decision": decision,
        "confidence_score": validation["confidence_score"],
        "valid": validation["valid"],
        "validation_reasons": validation["reasons"],
        "seniority": seniority,
        "work_model": work_model,
        "salary_estimation": salary_estimation,
        "contract_type": salary_estimation["contract_type"],
        "estimated_salary_min": salary_estimation["estimated_salary_min"],
        "estimated_salary_max": salary_estimation["estimated_salary_max"],
        "estimated_currency": salary_estimation["estimated_currency"],
        "salary_confidence": salary_estimation["salary_confidence"],
        "stack_detection": stack_detection,
        "risk_analysis": risk_analysis,
        "matched_skills": matched_skills,
        "matched_areas": matched_areas,
        "missing_skills": missing_skills,
        "risks": risks,
        "score_breakdown": breakdown,
        "score_penalties": penalties,
        "ats_keywords": ats_keywords,
        "description_hash": job.description_hash,
        "analyzed_at": utc_now(),
        "fit_summary": build_fit_summary(score, matched_skills, matched_areas, validation, seniority),
    }
    result["priority"] = calculate_local_priority(score, validation["confidence_score"], work_model, risks)
    result["ai_summary"] = build_ai_summary(job, stack_detection, seniority, work_model)
    result["match_reasoning"] = build_match_reasoning(result)
    result["resume_strategy"] = build_resume_strategy(result)
    result["cover_letter_angle"] = build_cover_letter_angle(result)
    return result


def render_report(job: Job, analysis: dict[str, Any]) -> str:
    # Import enhancements for score explanation
    try:
        from AUTOMATION.PLAYWRIGHT.enhancements import render_score_explanation
        score_explanation = render_score_explanation(analysis)
    except ImportError:
        score_explanation = ""
    priority = analysis.get("priority") or calculate_local_priority(
        analysis.get("score", 0),
        analysis.get("confidence_score", 0),
        analysis.get("work_model", "nao informado"),
        analysis.get("risks", []),
    )
    salary = analysis.get("salary_estimation", {})

    return f"""# Vaga

Titulo: {analysis['title']}
Empresa: {analysis['company']}
Modelo: {analysis.get('work_model', 'nao informado')}
Modalidade: {salary.get('contract_type', analysis.get('contract_type', 'unknown'))}
Faixa salarial estimada: {salary_range_text(salary)}
Senioridade: {analysis.get('seniority', {}).get('level', 'unknown')}
Priority: {str(priority).upper()}
Score: {analysis['score']}
Confidence: {analysis.get('confidence_score', 'n/a')}
Decision: {analysis['decision']}
URL: {analysis['url']}

## AI Summary

{bullet_list(analysis.get('ai_summary', []))}

## Stack Detectada

{render_stack_detection(analysis.get('stack_detection', {}))}

## Risk Analysis

{render_risk_analysis(analysis.get('risk_analysis', {}), analysis.get('risks', []))}

## Match Reasoning

{render_match_reasoning(analysis.get('match_reasoning', {}))}

## Description

{clean_description(job.description) or 'Descricao nao disponivel.'}

## Scoring Details

{render_score_breakdown(analysis)}

{score_explanation}

## Prepare Flow

- Estrategia de curriculo: {analysis.get('resume_strategy') or 'Usar curriculo base e revisar lacunas antes de personalizar.'}
- Angulo da cover letter: {analysis.get('cover_letter_angle') or 'Conectar o interesse de candidato com os problemas reais da vaga, mantendo carta curta e honesta.'}
- Comando: `python run.py prepare --job-file <arquivo>`
"""


def bullet_list(items: list[str]) -> str:
    if not items:
        return "- Nenhum item relevante identificado."
    return "\n".join(f"- {item}" for item in items)


def render_stack_detection(stack: dict[str, list[str]]) -> str:
    if not stack:
        return "- Stack nao detectada."
    labels = {
        "languages": "Linguagens",
        "frameworks": "Frameworks",
        "cloud": "Cloud",
        "database": "Banco",
        "frontend": "Frontend",
        "backend": "Backend",
        "automation": "Automacao",
        "ai": "IA",
        "devops": "DevOps",
    }
    lines = []
    for key, label in labels.items():
        lines.append(f"- {label}: {compact_list(stack.get(key, []))}")
    return "\n".join(lines)


def render_risk_analysis(risk_analysis: dict[str, Any], legacy_risks: list[str]) -> str:
    lines = [f"- Risk score: {risk_analysis.get('risk_score', 0)}"]
    items = risk_analysis.get("items", [])
    if items:
        for item in items:
            lines.append(f"- {item.get('label', item.get('code', 'risco'))} ({item.get('severity', 'n/a')}): {item.get('evidence', '')}")
    elif legacy_risks:
        lines.extend(f"- {risk}" for risk in legacy_risks)
    else:
        lines.append("- Nenhum risco relevante identificado.")
    return "\n".join(lines)


def render_match_reasoning(reasoning: dict[str, Any]) -> str:
    if not reasoning:
        return "- Raciocinio de match nao disponivel."
    lines = [f"- {reasoning.get('explanation', 'Score calculado pelas heuristicas locais.')}"]
    lines.append("")
    lines.append("Pontos positivos:")
    lines.extend(f"- {item}" for item in reasoning.get("positive_points", []) or ["Nenhum ponto positivo claro."])
    lines.append("")
    lines.append("Gaps:")
    lines.extend(f"- {item}" for item in reasoning.get("gaps", []) or ["Nenhum gap critico detectado."])
    return "\n".join(lines)


def render_score_breakdown(analysis: dict[str, Any]) -> str:
    breakdown = analysis.get("score_breakdown", {})
    penalties = analysis.get("score_penalties", {})
    lines = [f"- {key}: {value}" for key, value in breakdown.items()]
    active_penalties = [f"- {key}: {value}" for key, value in penalties.items() if value]
    if active_penalties:
        lines.append("")
        lines.append("Penalidades:")
        lines.extend(active_penalties)
    return "\n".join(lines) if lines else "- Breakdown nao disponivel."


def save_analysis(job: Job, analysis: dict[str, Any]) -> Path:
    reports_dir = ROOT / "GENERATED" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    _slug = slugify_job_name({"url": job.url, "title": job.title, "company": job.company})
    filename = f"{analysis['decision']}-{analysis['score']}-{_slug}.md"
    output = reports_dir / filename
    output.write_text(render_report(job, analysis), encoding="utf-8")

    record = {
        **analysis,
        "status": analysis["decision"],
    }
    append_unique_application(record)
    register_company_memory(analysis)
    update_metrics("total_analyzed")
    update_daily_analytics("jobs_analyzed")
    if analysis["decision"] == "save":
        update_daily_analytics("jobs_saved")
    return output


def mark_application_invalid(job: Job, analysis: dict[str, Any]) -> None:
    if not job.url:
        return
    path = ROOT / "DATA" / "applications.json"
    applications = read_json(path, [])
    if not isinstance(applications, list):
        return
    changed = False
    for item in applications:
        if normalize_signal(item.get("url", "")).rstrip("/") != normalize_signal(job.url).rstrip("/"):
            continue
        item["status"] = "invalid"
        item["decision"] = "invalid"
        item["confidence_score"] = analysis.get("confidence_score", 0)
        item["validation_reasons"] = analysis.get("validation_reasons", [])
        item["last_analyzed_at"] = utc_now()
        changed = True
    if changed:
        write_json(path, applications)


def mark_application_duplicate(job: Job, duplicate_of: str) -> None:
    if not job.url:
        return
    path = ROOT / "DATA" / "applications.json"
    applications = read_json(path, [])
    if not isinstance(applications, list):
        return
    changed = False
    for item in applications:
        if normalize_signal(item.get("url", "")).rstrip("/") != normalize_signal(job.url).rstrip("/"):
            continue
        item["status"] = "duplicate"
        item["decision"] = "duplicate"
        item["duplicate_of"] = duplicate_of
        item["last_analyzed_at"] = utc_now()
        changed = True
    if changed:
        write_json(path, applications)


def prepare_documents(job: Job, analysis: dict[str, Any]) -> dict[str, Path]:
    resume_template = read_text(ROOT / "TEMPLATES" / "resume_template.md")
    cover_template = read_text(ROOT / "TEMPLATES" / "cover_template.md")
    detected_stack = flatten_stack(analysis.get("stack_detection", {}))
    skills_source = sorted(set(analysis["matched_skills"] + detected_stack)) or PROFILE_SKILLS[:8]
    skills = "\n".join(f"- {skill}" for skill in skills_source[:14])
    projects = read_text(ROOT / "PROFILE" / "PROJECTS.md")
    experience = read_text(ROOT / "PROFILE" / "EXPERIENCE.md")

    resume = (
        resume_template
        .replace("{{SUMMARY}}", analysis["fit_summary"])
        .replace("{{SKILLS}}", skills)
        .replace("{{PROJECTS}}", projects)
        .replace("{{EXPERIENCE}}", experience)
    )

    cover = (
        cover_template
        .replace("{{JOB_TITLE}}", job.title)
        .replace("{{COMPANY}}", job.company)
        .replace("{{MATCHED_CONTEXT}}", ", ".join(analysis["matched_areas"] or ["seus objetivos de carreira"]))
        .replace("{{TECH_FOCUS}}", ", ".join(analysis["matched_skills"] or ["desenvolvimento e automacao"]))
    )

    _slug = slugify_job_name({"url": job.url, "title": job.title, "company": job.company})
    resume_path = ROOT / "GENERATED" / "resumes" / f"resume-{_slug}.md"
    cover_path = ROOT / "GENERATED" / "cover_letters" / f"cover-{_slug}.md"
    answers_path = ROOT / "GENERATED" / "answers" / f"answers-{_slug}.md"
    resume_path.parent.mkdir(parents=True, exist_ok=True)
    cover_path.parent.mkdir(parents=True, exist_ok=True)
    answers_path.parent.mkdir(parents=True, exist_ok=True)
    resume_path.write_text(resume, encoding="utf-8")
    cover_path.write_text(cover, encoding="utf-8")
    answers_path.write_text(render_answers(job, analysis), encoding="utf-8")
    register_resume_usage(job, analysis, resume_path, cover_path)
    update_metrics("total_prepared")
    update_daily_analytics("jobs_prepared")
    return {"resume": resume_path, "cover": cover_path, "answers": answers_path}


def render_answers(job: Job, analysis: dict[str, Any]) -> str:
    detected_stack = flatten_stack(analysis.get("stack_detection", {}))
    tech_focus = ", ".join((analysis["matched_skills"] + detected_stack)[:6] or ["desenvolvimento", "automacao"])
    salary_text = salary_range_text(analysis.get("salary_estimation", {}))
    if salary_text == "Nao estimada":
        salary_answer = "Estou aberto a conversar conforme responsabilidades, modelo de trabalho e faixa da vaga."
    else:
        salary_answer = f"Pelas informacoes da vaga, eu conversaria em torno de {salary_text}, ajustando conforme responsabilidades, beneficios e modalidade."
    return f"""# Respostas para candidatura

## Por que voce quer esta vaga?

Tenho interesse na vaga de {job.title} porque ela se conecta com meu foco em Backend, Automacao, IA aplicada e Fullstack. Vejo aderencia com {tech_focus} e acredito que posso contribuir com organizacao, aprendizado rapido e construcao de solucoes praticas.

## Fale sobre voce

Meu nome e candidato, curso Analise e Desenvolvimento de Sistemas e venho construindo base pratica em Python, C#, JavaScript, APIs, SQL, Git, Linux e automacao. Busco uma oportunidade junior, estagio ou trainee para crescer tecnicamente e contribuir em problemas reais.

## Por que devemos te considerar?

Porque tenho foco claro, estudo consistente e interesse em transformar tarefas repetitivas e problemas de sistemas em solucoes organizadas. Ainda estou em formacao, mas tenho boa base para aprender com o time e entregar com responsabilidade.

## Pretensao salarial

{salary_answer}

## Disponibilidade

Tenho disponibilidade para conversar sobre horarios e formato conforme o processo seletivo.
"""


def register_company_memory(analysis: dict[str, Any]) -> None:
    path = ROOT / "DATA" / "memory" / "companies.json"
    memory = read_json(path, {"schema_version": 1, "companies": []})
    companies = memory.setdefault("companies", [])
    company_name = analysis.get("company") or "Unknown"
    existing = next((item for item in companies if item.get("name", "").lower() == company_name.lower()), None)
    entry = existing or {
        "name": company_name,
        "status": "active",
        "source": analysis.get("source", "unknown"),
        "roles_seen": [],
        "stack": [],
        "outcomes": [],
        "notes": "",
    }
    if analysis.get("title") and analysis["title"] not in entry["roles_seen"]:
        entry["roles_seen"].append(analysis["title"])
    for skill in sorted(set(analysis.get("matched_skills", []) + flatten_stack(analysis.get("stack_detection", {})))):
        if skill not in entry["stack"]:
            entry["stack"].append(skill)
    entry["last_score"] = analysis.get("score")
    entry["last_decision"] = analysis.get("decision")
    entry["last_seen"] = utc_now()
    if existing is None:
        companies.append(entry)
    write_json(path, memory)


def register_resume_usage(job: Job, analysis: dict[str, Any], resume_path: Path, cover_path: Path) -> None:
    path = ROOT / "DATA" / "memory" / "resume_usage.json"
    memory = read_json(path, {"schema_version": 1, "usage": []})
    memory.setdefault("usage", []).append({
        "date": utc_now(),
        "job_id": analysis.get("id"),
        "company": job.company,
        "role": job.title,
        "resume_path": str(resume_path.relative_to(ROOT)),
        "cover_letter_path": str(cover_path.relative_to(ROOT)),
        "score": analysis.get("score"),
        "outcome": "prepared_for_human_review",
    })
    write_json(path, memory)


def analyze_folder(folder: Path) -> list[Path]:
    outputs: list[Path] = []
    skipped: list[str] = []
    candidates: list[tuple[Path, Job, dict[str, Any]]] = []
    for path in sorted(folder.glob("*")):
        if path.suffix.lower() not in {".md", ".json"}:
            continue
        job = load_job(path)
        analysis = analyze_job(job)
        candidates.append((path, job, analysis))

    best_by_url: dict[str, tuple[Path, Job, dict[str, Any]]] = {}
    for candidate in candidates:
        path, job, analysis = candidate
        key = job_identity_key(job, path.name)
        existing = best_by_url.get(key)
        if existing is None or analysis_quality_key(job, analysis, path.name) > analysis_quality_key(existing[1], existing[2], existing[0].name):
            if existing is not None:
                skipped.append(f"{existing[0].name}: duplicata inferior de {key}")
            best_by_url[key] = candidate
        else:
            skipped.append(f"{path.name}: duplicata inferior de {key}")

    best_by_content: dict[str, tuple[Path, Job, dict[str, Any]]] = {}
    ordered_candidates = list(best_by_url.values())
    for candidate in ordered_candidates:
        path, job, analysis = candidate
        content_key = job_content_key(job)
        if not content_key:
            best_by_content[f"path:{path.name}"] = candidate
            continue
        existing = best_by_content.get(content_key)
        if existing is None or analysis_quality_key(job, analysis, path.name) > analysis_quality_key(existing[1], existing[2], existing[0].name):
            if existing is not None:
                skipped.append(f"{existing[0].name}: conteudo duplicado inferior a {path.name}")
                mark_application_duplicate(existing[1], job.url)
            best_by_content[content_key] = candidate
        else:
            skipped.append(f"{path.name}: conteudo duplicado inferior a {existing[0].name}")
            mark_application_duplicate(job, existing[1].url)

    for path, job, analysis in best_by_content.values():
        if analysis.get("decision") == "invalid":
            skipped.append(f"{path.name}: {', '.join(analysis.get('validation_reasons', [])) or 'invalid'}")
            mark_application_invalid(job, analysis)
            continue
        outputs.append(save_analysis(job, analysis))
    append_log(
        ROOT / "LOGS" / "daily_run.md",
        datetime.now().isoformat(timespec="minutes"),
        [
            f"- Analise em lote: {len(outputs)} arquivo(s) em `{folder}`.",
            f"- Ignoradas por dados invalidos: {len(skipped)}.",
            *[f"  - {item}" for item in skipped[:20]],
        ],
    )
    return outputs


def find_better_pending_duplicate(current_path: Path, job: Job, analysis: dict[str, Any]) -> tuple[Path, str] | None:
    folder = current_path.parent if current_path.parent.exists() else ROOT / "JOBS" / "pending"
    current_url_key = job_identity_key(job, current_path.name)
    current_content_key = job_content_key(job)
    current_quality = analysis_quality_key(job, analysis, current_path.name)
    for path in sorted(folder.glob("*")):
        if path.resolve() == current_path.resolve() or path.suffix.lower() not in {".md", ".json"}:
            continue
        other_job = load_job(path)
        other_analysis = analyze_job(other_job)
        same_url = job_identity_key(other_job, path.name) == current_url_key
        same_content = bool(current_content_key and job_content_key(other_job) == current_content_key)
        if not same_url and not same_content:
            continue
        other_quality = analysis_quality_key(other_job, other_analysis, path.name)
        if other_quality > current_quality:
            reason = "mesma URL" if same_url else "mesmo conteudo"
            return path, reason
    return None


def update_metrics(field: str) -> None:
    path = ROOT / "DATA" / "metrics.json"
    metrics = read_json(path, {})
    metrics[field] = int(metrics.get(field, 0)) + 1
    metrics["last_updated"] = datetime.now().isoformat(timespec="seconds")
    write_json(path, metrics)


def update_daily_analytics(field: str) -> None:
    path = ROOT / "ANALYTICS" / "daily_metrics.json"
    metrics = read_json(path, {})
    if not metrics:
        metrics = {"schema_version": 1, "date": datetime.now().date().isoformat()}
    metrics[field] = int(metrics.get(field, 0)) + 1
    metrics["last_updated"] = datetime.now().isoformat(timespec="seconds")
    write_json(path, metrics)


def validate_structure() -> list[str]:
    required = [
        "README.md",
        "SYSTEM/MASTER_PROMPT.md",
        "SYSTEM/OPERATING_MANUAL.md",
        "SYSTEM/RULES.md",
        "SYSTEM/OBJECTIVES.md",
        "SYSTEM/WORKFLOW.md",
        "SYSTEM/MEMORY.md",
        "SYSTEM/PERSONALITY.md",
        "SYSTEM/MODES/AGGRESSIVE.md",
        "SYSTEM/MODES/BALANCED.md",
        "SYSTEM/MODES/SAFE.md",
        "SYSTEM/MODES/STEALTH.md",
        "SYSTEM/MEMORY/daily_log.md",
        "SYSTEM/MEMORY/successful_patterns.md",
        "SYSTEM/MEMORY/failed_patterns.md",
        "SYSTEM/MEMORY/companies_memory.md",
        "SYSTEM/MEMORY/best_answers.md",
        "SYSTEM/MEMORY/best_times.md",
        "SYSTEM/MEMORY/recurring_stacks.md",
        "SYSTEM/SCORING/weights.md",
        "SYSTEM/SCORING/rules.md",
        "SYSTEM/SCORING/scoring_rules.md",
        "SYSTEM/SCORING/priority_matrix.md",
        "SYSTEM/SCORING/examples.md",
        "SYSTEM/SELF_IMPROVEMENT.md",
        "TASKS/TODAY.md",
        "TASKS/PENDING.md",
        "TASKS/COMPLETED.md",
        "TASKS/PRIORITIES.md",
        "COMMANDS/apply_jobs.md",
        "COMMANDS/analyze_jobs.md",
        "COMMANDS/find_remote_jobs.md",
        "COMMANDS/generate_cover_letters.md",
        "COMMANDS/optimize_linkedin.md",
        "COMMANDS/optimize_resume.md",
        "COMMANDS/daily_run.md",
        "COMMANDS/stealth_mode.md",
        "FLOWS/daily_apply_flow.md",
        "FLOWS/linkedin_optimization_flow.md",
        "FLOWS/resume_generation_flow.md",
        "FLOWS/stealth_apply_flow.md",
        "FLOWS/company_research_flow.md",
        "COMPANIES/nubank.md",
        "COMPANIES/mercado_livre.md",
        "COMPANIES/ifood.md",
        "COMPANIES/stone.md",
        "COMPANIES/picpay.md",
        "LINKEDIN/headline.md",
        "LINKEDIN/about.md",
        "LINKEDIN/experience.md",
        "LINKEDIN/keywords.md",
        "LINKEDIN/networking_templates.md",
        "LINKEDIN/recruiter_messages.md",
        "LINKEDIN/connection_requests.md",
        "LINKEDIN/posts/content_plan.md",
        "LINKEDIN/posts/technical_posts.md",
        "KNOWLEDGE/backend_terms.md",
        "KNOWLEDGE/frontend_terms.md",
        "KNOWLEDGE/ats_keywords.md",
        "KNOWLEDGE/recruiter_patterns.md",
        "KNOWLEDGE/recruiter_psychology.md",
        "KNOWLEDGE/hiring_patterns.md",
        "KNOWLEDGE/remote_work_patterns.md",
        "KNOWLEDGE/automation_terminology.md",
        "KNOWLEDGE/linkedin_optimization.md",
        "ANALYTICS/daily_metrics.json",
        "ANALYTICS/success_rate.json",
        "ANALYTICS/response_rate.json",
        "ANALYTICS/ats_performance.json",
        "ANALYTICS/best_resume_patterns.json",
        "ANALYTICS/best_companies.json",
        "ANALYTICS/metrics_dashboard_structure.md",
        "DATA/memory/companies.json",
        "DATA/memory/resume_usage.json",
        "DATA/memory/patterns.json",
        "LOGS/daily_run.md",
        "LOGS/automation_events.md",
        "LOGS/linkedin_optimization.md",
        "AUTOMATION/ANTI_DETECTION/fingerprints.json",
        "AUTOMATION/ANTI_DETECTION/user_agents.json",
        "AUTOMATION/ANTI_DETECTION/behavior_patterns.md",
        "PROFILE/IDENTITY.md",
        "PROFILE/SKILLS.md",
        "PROFILE/EXPERIENCE.md",
        "PROFILE/PROJECTS.md",
        "PROFILE/CAREER_GOALS.md",
        "PROFILE/JOB_PREFERENCES.md",
        "PROFILE/BLACKLIST.md",
        "PROFILE/LINKS.md",
        "RESUMES/master_resume.md",
        "RESUMES/backend_resume.md",
        "RESUMES/frontend_resume.md",
        "RESUMES/ats_template.md",
        "AUTOMATION/PLAYWRIGHT/linkedin_apply.py",
        "AUTOMATION/PLAYWRIGHT/linkedin_scraper.py",
        "AUTOMATION/PLAYWRIGHT/indeed_scraper.py",
        "AUTOMATION/PLAYWRIGHT/session_manager.py",
        "AUTOMATION/PLAYWRIGHT/stealth.py",
        "AUTOMATION/PLAYWRIGHT/utils.py",
        "PROMPTS/analyze_job.md",
        "PROMPTS/generate_resume.md",
        "PROMPTS/generate_cover.md",
        "PROMPTS/answer_questions.md",
        "PROMPTS/optimize_linkedin.md",
        "PROMPTS/auto_apply.md",
        "DATA/applications.json",
        "DATA/companies.json",
        "DATA/metrics.json",
        "DATA/blacklist.json",
        "TEMPLATES/resume_template.md",
        "TEMPLATES/cover_template.md",
        "TEMPLATES/answers_template.md",
        "SCRIPTS/install.bat",
        "SCRIPTS/start.bat",
        "SCRIPTS/setup.ps1",
        "SCRIPTS/install_playwright.bat",
        "requirements.txt",
        ".gitignore",
        "run.py",
    ]
    missing = [item for item in required if not (ROOT / item).exists()]
    required_dirs = [
        "JOBS/pending",
        "JOBS/saved",
        "JOBS/applied",
        "JOBS/rejected",
        "GENERATED/reports",
        "GENERATED/resumes",
        "GENERATED/cover_letters",
        "GENERATED/answers",
        "GENERATED/screenshots",
        "LOGS",
        "FLOWS",
        "COMPANIES",
    ]
    missing.extend([item for item in required_dirs if not (ROOT / item).is_dir()])
    return missing


def validate_imports() -> list[str]:
    errors: list[str] = []
    for path in (ROOT / "AUTOMATION" / "PLAYWRIGHT").glob("*.py"):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        if spec is None:
            errors.append(f"{path}: spec invalido")
    return errors


def validate_playwright_runtime() -> list[str]:
    errors: list[str] = []
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto("about:blank")
            browser.close()
    except Exception as exc:
        errors.append(f"playwright runtime falhou: {exc}")
    return errors


async def linkedin_login() -> None:
    from session_manager import open_login_session

    await open_login_session()


async def linkedin_search(keywords: str, location: str, limit: int) -> None:
    from linkedin_scraper import run_search

    jobs = await run_search(keywords, location, limit)
    print(f"{len(jobs)} vaga(s) coletadas e salvas.")


def run_daily_summary() -> None:
    today = datetime.now().date().isoformat()
    metrics = read_json(ROOT / "ANALYTICS" / "daily_metrics.json", {})
    applications = read_json(ROOT / "DATA" / "applications.json", [])
    lines = [
        f"- Data: {today}",
        f"- Vagas no historico: {len(applications) if isinstance(applications, list) else 0}",
        f"- Vagas analisadas hoje: {metrics.get('jobs_analyzed', 0)}",
        f"- Vagas preparadas hoje: {metrics.get('jobs_prepared', 0)}",
        f"- Respostas recebidas: {metrics.get('responses_received', 0)}",
        "- Proxima acao: revisar `GENERATED/reports` e preparar envio manual das vagas `apply`.",
    ]
    append_log(ROOT / "LOGS" / "daily_run.md", f"Resumo {today}", lines)
    print("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description="JobAgent workspace OS.")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser("analyze", help="Analisa uma vaga local.")
    analyze.add_argument("--job-file", required=True)

    analyze_folder_parser = sub.add_parser("analyze-folder", help="Analisa todas as vagas de uma pasta.")
    analyze_folder_parser.add_argument("--folder", default="JOBS/pending")

    prepare = sub.add_parser("prepare", help="Analisa e gera documentos locais.")
    prepare.add_argument("--job-file", required=True)

    sub.add_parser("validate", help="Valida estrutura e imports.")
    sub.add_parser("validate-playwright", help="Valida import runtime do Playwright.")
    sub.add_parser("daily-summary", help="Registra e imprime resumo operacional diario.")
    sub.add_parser("linkedin-login", help="Abre LinkedIn para login persistente.")

    linkedin = sub.add_parser("linkedin-search", help="Pesquisa vagas no LinkedIn.")
    linkedin.add_argument("--keywords", required=True)
    linkedin.add_argument("--location", default="")
    linkedin.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()

    if args.command == "analyze":
        job_path = Path(args.job_file)
        job = load_job(job_path)
        analysis = analyze_job(job)
        better_duplicate = find_better_pending_duplicate(job_path, job, analysis)
        if better_duplicate:
            better_path, reason = better_duplicate
            print(f"Vaga ignorada: duplicata inferior por {reason}.")
            print(f"Use o arquivo melhor: {better_path}")
            return
        if analysis.get("decision") == "invalid":
            print("Vaga ignorada: dados invalidos ou captura incompleta.")
            print("Motivos: " + ", ".join(analysis.get("validation_reasons", []) or ["invalid"]))
            return
        output = save_analysis(job, analysis)
        print(f"Analise salva em {output}")
        print(
            f"Score: {analysis['score']} | Confianca: {analysis.get('confidence_score', 'n/a')} "
            f"| Decisao: {analysis['decision']}"
        )
    elif args.command == "analyze-folder":
        outputs = analyze_folder(Path(args.folder))
        print(f"{len(outputs)} relatorio(s) gerado(s).")
        for output in outputs:
            print(output)
    elif args.command == "prepare":
        job_path = Path(args.job_file)
        job = load_job(job_path)
        analysis = analyze_job(job)
        better_duplicate = find_better_pending_duplicate(job_path, job, analysis)
        if better_duplicate:
            better_path, reason = better_duplicate
            print(f"Prepare bloqueado: duplicata inferior por {reason}.")
            print(f"Use o arquivo melhor: {better_path}")
            return
        if analysis.get("decision") == "invalid":
            print("Vaga ignorada: dados invalidos ou captura incompleta.")
            print("Motivos: " + ", ".join(analysis.get("validation_reasons", []) or ["invalid"]))
            return
        if analysis.get("decision") == "reject":
            print("Prepare bloqueado: a vaga foi classificada como reject.")
            print("Motivos: " + ", ".join(analysis.get("risks", []) or ["score abaixo do minimo"]))
            return
        if int(analysis.get("confidence_score", 0)) < 55:
            print("Prepare bloqueado: confianca baixa demais para gerar materiais.")
            print("Revise ou recapture a vaga antes de preparar documentos.")
            return
        report = save_analysis(job, analysis)
        docs = prepare_documents(job, analysis)
        print(f"Relatorio: {report}")
        print(f"Curriculo: {docs['resume']}")
        print(f"Cover letter: {docs['cover']}")
        print(f"Respostas: {docs['answers']}")
    elif args.command == "validate":
        missing = validate_structure()
        import_errors = validate_imports()
        if missing or import_errors:
            if missing:
                print("Arquivos ausentes:")
                print("\n".join(f"- {item}" for item in missing))
            if import_errors:
                print("Erros de import:")
                print("\n".join(f"- {item}" for item in import_errors))
            raise SystemExit(1)
        print("Estrutura e imports basicos validados.")
    elif args.command == "validate-playwright":
        errors = validate_playwright_runtime()
        if errors:
            print("\n".join(errors))
            raise SystemExit(1)
        print("Playwright Chromium validado com launch headless.")
    elif args.command == "daily-summary":
        run_daily_summary()
    elif args.command == "linkedin-login":
        asyncio.run(linkedin_login())
    elif args.command == "linkedin-search":
        asyncio.run(linkedin_search(args.keywords, args.location, args.limit))


if __name__ == "__main__":
    main()
