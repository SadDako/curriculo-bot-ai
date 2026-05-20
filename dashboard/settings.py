from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def _csv_env(name: str, default: str) -> list[str]:
    values = [item.strip() for item in os.getenv(name, default).split(",")]
    return [item for item in values if item]


@dataclass(frozen=True)
class Settings:
    environment: str
    dashboard_host: str
    dashboard_port: int
    allowed_hosts: list[str]
    enable_browser_automation: bool


def load_settings() -> Settings:
    environment = os.getenv("JOBAGENT_ENV", "development").strip().lower()
    if environment not in {"development", "test", "production"}:
        raise RuntimeError("JOBAGENT_ENV must be development, test or production.")

    raw_port = os.getenv("DASHBOARD_PORT", "8501").strip()
    if not raw_port.isdigit():
        raise RuntimeError("DASHBOARD_PORT must be a number.")

    return Settings(
        environment=environment,
        dashboard_host=os.getenv("DASHBOARD_HOST", "127.0.0.1").strip() or "127.0.0.1",
        dashboard_port=int(raw_port),
        allowed_hosts=_csv_env("DASHBOARD_ALLOWED_HOSTS", "127.0.0.1,localhost"),
        enable_browser_automation=os.getenv("ENABLE_BROWSER_AUTOMATION", "false").strip().lower() == "true",
    )


settings = load_settings()
