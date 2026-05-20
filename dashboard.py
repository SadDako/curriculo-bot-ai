from dashboard.app import app
from dashboard.settings import settings


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.dashboard_host, port=settings.dashboard_port, reload=False)
