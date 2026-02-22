from __future__ import annotations

from datetime import datetime, timezone


def app(environ, start_response):
    """Minimal WSGI entrypoint for Vercel Python runtime.

    Streamlit is not compatible with Vercel serverless execution for full interactive UI,
    so this endpoint provides a stable health/info response instead of 404.
    """

    now = datetime.now(timezone.utc).isoformat()
    body = (
        "{\n"
        '  "service": "tradiempro",\n'
        '  "status": "ok",\n'
        '  "message": "Deployment is reachable. Streamlit UI should be run on Streamlit Cloud/Render/Railway.",\n'
        f'  "timestamp_utc": "{now}"\n'
        "}\n"
    ).encode("utf-8")

    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Cache-Control", "no-store"),
        ("Content-Length", str(len(body))),
    ]
    start_response("200 OK", headers)
    return [body]
