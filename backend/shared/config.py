from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@db:5432/yourbd"
    redis_url: str = "redis://redis:6379/0"

    supabase_jwt_secret: str = "dev-only-local-secret-change-me"
    supabase_jwks_url: str = ""
    internal_service_token: str = "dev-only-internal-token-change-me"

    imgbb_api_key: str = "changeme-imgbb-api-key"
    media_upload_max_mb: int = 10
    media_upload_rate_per_hour: int = 30

    issues_service_url: str = "http://issues-service:8000"
    ai_engine_service_url: str = "http://ai-engine-service:8000"
    business_service_url: str = "http://business-service:8000"
    rewards_service_url: str = "http://rewards-service:8000"
    notification_service_url: str = "http://notification-service:8000"
    analytics_service_url: str = "http://analytics-service:8000"

    payment_gateway_mode: str = "sandbox"
    bkash_api_key: str = "changeme"
    nagad_api_key: str = "changeme"

    cv_model_path: str = "/models/mobilenetv3_small.onnx"

    environment: str = "development"
    log_level: str = "info"


@lru_cache
def get_settings() -> Settings:
    return Settings()
