import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from Map.app.api.routes.config import router as config_router
from Map.app.api.routes.places import router as places_router
from Map.app.api.routes.search import router as search_router
from Map.app.core.config import get_settings
from Map.app.core.errors import SearchError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_ROOT = PROJECT_ROOT / "public"
settings = get_settings()

app = FastAPI(title=settings.app_name)
app.include_router(search_router, prefix="/api")
app.include_router(places_router, prefix="/api")
app.include_router(config_router, prefix="/api")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(SearchError)
async def handle_search_error(_request: Request, error: SearchError):
    del _request
    if error.status_code >= 500:
        print(f"Search request failed: {error}", file=sys.stderr, flush=True)
    return JSONResponse(
        status_code=error.status_code,
        content={"error": str(error)},
    )


app.mount("/", StaticFiles(directory=PUBLIC_ROOT, html=True), name="public")


def main() -> None:
    print(f"HeatGuard is running at http://{settings.host}:{settings.port}", flush=True)
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
