from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from dashboard.services import data
from dashboard.services.paths import DASHBOARD_DIR, ROOT
from dashboard.settings import settings


router = APIRouter()
templates = Jinja2Templates(directory=DASHBOARD_DIR / "templates")


def filter_params(request: Request) -> dict[str, str]:
    return {key: value for key, value in request.query_params.items()}


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    filters = filter_params(request)
    jobs = data.filtered_jobs(filters)
    metrics = data.analytics(jobs)
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "jobs": jobs,
            "columns": data.kanban_columns(jobs),
            "metrics": metrics,
            "filters": filters,
            "active": "dashboard",
        },
    )


@router.get("/kanban", response_class=HTMLResponse)
def kanban(request: Request) -> HTMLResponse:
    filters = filter_params(request)
    jobs = data.filtered_jobs(filters)
    return templates.TemplateResponse(
        "components/kanban_board.html",
        {"request": request, "columns": data.kanban_columns(jobs), "filters": filters},
    )


@router.get("/jobs", response_class=HTMLResponse)
def jobs_table(request: Request) -> HTMLResponse:
    filters = filter_params(request)
    jobs = data.filtered_jobs(filters)
    return templates.TemplateResponse(
        "components/job_table.html",
        {"request": request, "jobs": jobs, "filters": filters},
    )


@router.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_detail(request: Request, job_id: str) -> HTMLResponse:
    job = data.get_job(job_id)
    if job is None:
        return templates.TemplateResponse("not_found.html", {"request": request, "job_id": job_id}, status_code=404)
    return templates.TemplateResponse(
        "job_detail.html",
        {
            "request": request,
            "job": job,
            "metrics": data.analytics(),
            "active": "jobs",
        },
    )


@router.get("/analytics", response_class=HTMLResponse)
def analytics_page(request: Request) -> HTMLResponse:
    jobs = data.load_jobs()
    return templates.TemplateResponse(
        "analytics.html",
        {
            "request": request,
            "jobs": jobs,
            "metrics": data.analytics(jobs),
            "active": "analytics",
        },
    )


@router.post("/jobs/{job_id}/status/{status}", response_class=HTMLResponse)
def update_status(request: Request, job_id: str, status: str, view: str = "row") -> HTMLResponse:
    allowed = {"apply", "save", "review", "reject", "applied"}
    if status not in allowed:
        return PlainTextResponse("Status inválido", status_code=400)
    updated = data.update_job_status(job_id, status)
    job = data.get_job(job_id)
    if request.headers.get("hx-request") and job:
        if view == "card":
            return templates.TemplateResponse("components/job_card.html", {"request": request, "job": job})
        if view == "focus":
            candidates = data.focus_candidates()
            index = next((idx for idx, item in enumerate(candidates) if item.get("id") == job_id), 0)
            next_index = min(index, max(len(candidates) - 1, 0))
            next_job = candidates[next_index] if candidates else job
            return templates.TemplateResponse(
                "components/focus_session.html",
                {
                    "request": request,
                    "job": next_job,
                    "index": next_index,
                    "total": len(candidates),
                    "resume_preview": data.artifact_preview(next_job.get("paths", {}).get("resume", "")),
                    "cover_preview": data.artifact_preview(next_job.get("paths", {}).get("cover", "")),
                },
            )
        return templates.TemplateResponse("components/job_row.html", {"request": request, "job": job})
    if not updated:
        return PlainTextResponse("Vaga não encontrada", status_code=404)
    return RedirectResponse(url=f"/jobs/{job_id}", status_code=303)


@router.get("/artifact", response_model=None)
def artifact(path: str):
    artifact_path = data.artifact_path(path)
    if artifact_path is None:
        return PlainTextResponse("Arquivo não encontrado.", status_code=404)
    media_type = media_type_for(artifact_path)
    return FileResponse(artifact_path, media_type=media_type, filename=artifact_path.name if media_type == "application/octet-stream" else None)


@router.get("/focus", response_class=HTMLResponse)
def focus(request: Request, index: int = 0) -> HTMLResponse:
    candidates = data.focus_candidates()
    if not candidates:
        return templates.TemplateResponse("focus.html", {"request": request, "job": None, "index": 0, "total": 0, "active": "apply"})
    index = max(0, min(index, len(candidates) - 1))
    job = candidates[index]
    return templates.TemplateResponse(
        "focus.html",
        {
            "request": request,
            "job": job,
            "index": index,
            "total": len(candidates),
            "resume_preview": data.artifact_preview(job.get("paths", {}).get("resume", "")),
            "cover_preview": data.artifact_preview(job.get("paths", {}).get("cover", "")),
            "active": "apply",
        },
    )


@router.get("/focus/session", response_class=HTMLResponse)
def focus_session(request: Request, index: int = 0) -> HTMLResponse:
    candidates = data.focus_candidates()
    if not candidates:
        return templates.TemplateResponse("components/focus_empty.html", {"request": request})
    index = max(0, min(index, len(candidates) - 1))
    job = candidates[index]
    return templates.TemplateResponse(
        "components/focus_session.html",
        {
            "request": request,
            "job": job,
            "index": index,
            "total": len(candidates),
            "resume_preview": data.artifact_preview(job.get("paths", {}).get("resume", "")),
            "cover_preview": data.artifact_preview(job.get("paths", {}).get("cover", "")),
        },
    )


@router.get("/queue", response_class=HTMLResponse)
def queue_page(request: Request) -> HTMLResponse:
    jobs = data.load_jobs()
    return templates.TemplateResponse(
        "queue.html",
        {
            "request": request,
            "jobs": jobs,
            "columns": data.kanban_columns(jobs),
            "metrics": data.analytics(jobs),
            "filters": {},
            "active": "queue",
            "title": "Queue",
        },
    )


@router.get("/apply", response_class=HTMLResponse)
def apply_page(request: Request) -> HTMLResponse:
    jobs = [job for job in data.load_jobs() if job.get("decision") == "apply"]
    return templates.TemplateResponse(
        "queue.html",
        {
            "request": request,
            "jobs": jobs,
            "columns": data.kanban_columns(jobs),
            "metrics": data.analytics(jobs),
            "filters": {},
            "active": "apply",
            "title": "Apply",
        },
    )


@router.get("/saved", response_class=HTMLResponse)
def saved_page(request: Request) -> HTMLResponse:
    jobs = [job for job in data.load_jobs() if job.get("decision") == "save"]
    return templates.TemplateResponse(
        "queue.html",
        {
            "request": request,
            "jobs": jobs,
            "columns": data.kanban_columns(jobs),
            "metrics": data.analytics(jobs),
            "filters": {},
            "active": "saved",
            "title": "Saved",
        },
    )


@router.get("/companies", response_class=HTMLResponse)
def companies_page(request: Request) -> HTMLResponse:
    jobs = data.load_jobs()
    return templates.TemplateResponse(
        "companies.html",
        {
            "request": request,
            "jobs": jobs,
            "metrics": data.analytics(jobs),
            "memory": data.company_memory(),
            "active": "companies",
        },
    )


@router.get("/timeline", response_class=HTMLResponse)
def timeline_page(request: Request) -> HTMLResponse:
    jobs = data.load_jobs()
    events = []
    for job in jobs:
        for item in job.get("timeline", []):
            events.append({"job": job, **item})
    events = sorted(events, key=lambda item: item.get("time", ""), reverse=True)
    return templates.TemplateResponse(
        "timeline.html",
        {"request": request, "events": events[:80], "active": "timeline"},
    )


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("settings.html", {"request": request, "active": "settings", "root": ROOT})


def media_type_for(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".png":
        return "image/png"
    if suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if suffix == ".html":
        return "text/plain; charset=utf-8"
    if suffix == ".md":
        return "text/plain; charset=utf-8"
    return "application/octet-stream"


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.environment}
