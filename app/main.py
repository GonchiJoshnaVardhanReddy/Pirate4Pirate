from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import api_router, core_router
from app.security.rate_limiter import InMemoryRateLimiter, resolve_rate_limit_scope
from app.security.sanitization import (
    body_has_disallowed_control_chars,
    request_has_disallowed_control_chars,
)
from app.utils.config import settings


app = FastAPI(
    title="SurakshaAI Backend",
    description="Offline-capable cybersecurity backend APIs",
    version="0.1.0",
)
app.include_router(api_router, prefix="/api")
app.include_router(core_router)
rate_limiter = InMemoryRateLimiter()


@app.middleware("http")
async def sanitize_request_middleware(request: Request, call_next):
    max_body_bytes = settings.security.max_request_body_bytes

    content_length_header = request.headers.get("content-length")
    if content_length_header:
        try:
            content_length = int(content_length_header)
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
        if content_length > max_body_bytes:
            return JSONResponse(
                status_code=413,
                content={"detail": f"Request body exceeds {max_body_bytes} bytes limit."},
            )

    for _, value in request.query_params.multi_items():
        if request_has_disallowed_control_chars(value):
            return JSONResponse(
                status_code=400,
                content={"detail": "Query string contains disallowed control characters."},
            )

    content_type = request.headers.get("content-type", "").lower()
    if request.method in {"POST", "PUT", "PATCH"} and "application/json" in content_type:
        body = await request.body()
        if len(body) > max_body_bytes:
            return JSONResponse(
                status_code=413,
                content={"detail": f"Request body exceeds {max_body_bytes} bytes limit."},
            )

        if settings.security.block_control_chars and body_has_disallowed_control_chars(body):
            return JSONResponse(
                status_code=400,
                content={"detail": "Request body contains disallowed control characters."},
            )

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        request = Request(request.scope, receive)

    return await call_next(request)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client and request.client.host else "unknown"
    scope, limit = resolve_rate_limit_scope(request.url.path)
    allowed, retry_after = rate_limiter.allow(key=f"{client_ip}:{scope}", limit=limit)
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": f"Rate limit exceeded for {scope}. Try again later."},
            headers={"Retry-After": str(retry_after)},
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Scope"] = scope
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "model_url": settings.model_url,
        "database_url": settings.database_url,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
