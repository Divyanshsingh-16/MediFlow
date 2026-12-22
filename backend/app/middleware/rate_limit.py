import time

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

AUTH_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register-organization",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
    "/api/v1/auth/refresh",
}


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP sliding-window limit for authentication endpoints.

    This is an in-process limiter suitable for a single API instance. Deployments
    with multiple API replicas should back the counters with Redis (documented in
    the security model).
    """

    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.hits: dict[tuple[str, str, int], int] = {}

    async def dispatch(self, request: Request, call_next):
        if request.method == "POST" and request.url.path in AUTH_PATHS:
            client = request.client.host if request.client else "unknown"
            window = int(time.time() // self.window_seconds)
            key = (client, request.url.path, window)
            self.hits[key] = self.hits.get(key, 0) + 1
            if len(self.hits) > 5000:
                self.hits = {k: v for k, v in self.hits.items() if k[2] == window}
            if self.hits[key] > self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={"error": {"code": "rate_limited", "message": "Too many requests. Try again shortly."}},
                )
        return await call_next(request)
