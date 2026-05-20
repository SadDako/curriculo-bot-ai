from __future__ import annotations

from pathlib import Path


DASHBOARD_DIR = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[2]

JOBS_DIR = ROOT / "JOBS"
GENERATED_DIR = ROOT / "GENERATED"
DATA_DIR = ROOT / "DATA"
LOGS_DIR = ROOT / "LOGS"
MEMORY_DIR = ROOT / "DATA" / "memory"
SYSTEM_MEMORY_DIR = ROOT / "SYSTEM" / "MEMORY"

APPLICATIONS_PATH = DATA_DIR / "applications.json"
RESUME_USAGE_PATH = MEMORY_DIR / "resume_usage.json"
COMPANY_MEMORY_PATH = MEMORY_DIR / "companies.json"
