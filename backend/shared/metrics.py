"""Request count, latency and errors per route at /metrics, for Prometheus."""

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator


def add_metrics(app: FastAPI) -> None:
    # Off unless ENABLE_METRICS=true (docker compose sets it): on Render every
    # service has a public URL, so /metrics there would be readable by anyone.
    Instrumentator(
        should_respect_env_var=True,
        env_var_name="ENABLE_METRICS",
        excluded_handlers=["/metrics", "/healthz"],
    ).instrument(app).expose(app, include_in_schema=False)
