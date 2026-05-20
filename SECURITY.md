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
