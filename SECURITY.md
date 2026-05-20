# Security Policy

## Public Repository Safety

This project is designed to keep personal job-search data out of Git.

Ignored by default:

- `.env` and other local secret files
- Playwright sessions, cookies and storage state
- generated resumes, cover letters, answers, screenshots and HTML dumps
- local application history, analytics, logs and task files
- personal profile, resume and LinkedIn working files

## Reporting a Vulnerability

Open a GitHub issue with a minimal reproduction and mark it as security-sensitive.
Do not publish tokens, cookies, private resumes, personal profile data or browser session files.

## Operational Notes

Browser automation is disabled by default. To run LinkedIn/Indeed browser flows locally, copy `.env.example` to `.env`, set `ENABLE_BROWSER_AUTOMATION=true`, and keep `.sessions/` private.

## Defense in Depth

Multiple layers of protection are configured:

- **`.gitignore`** blocks all personal directories (`PROFILE/`, `LINKEDIN/`, `JOBS/`, `RESUMES/`, `GENERATED/`, `LOGS/`, `ANALYTICS/`, `TASKS/`, `SYSTEM/MEMORY/`), session files, cookies and `.env`.
- **Pre-commit hooks** (`.pre-commit-config.yaml`) run `gitleaks`, `detect-secrets`, private-key detection and large-file guard on every commit. Install with `pre-commit install`.
- **CI secret smoke test** (`.github/workflows/ci.yml`) runs a `git grep` pattern check on every push and PR.
- **Dashboard hardening**: `TrustedHostMiddleware`, environment validation, no stack traces in production, HTML artifacts served as text to prevent accidental execution.
- **Browser automation opt-in**: requires explicit `ENABLE_BROWSER_AUTOMATION=true` in `.env`.
