"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _parse_csv_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "TestForge")
    app_env: str = os.getenv("APP_ENV", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./testforge.db")

    # Safety limits for load testing
    max_concurrent_requests: int = min(
        int(os.getenv("MAX_CONCURRENT_REQUESTS", "20")), 20
    )
    max_total_requests: int = min(
        int(os.getenv("MAX_TOTAL_REQUESTS", "500")), 500
    )
    max_request_timeout_seconds: float = min(
        float(os.getenv("MAX_REQUEST_TIMEOUT_SECONDS", "10.0")), 10.0
    )

    @property
    def allowed_load_test_hosts(self) -> set[str]:
        """Return the set of hosts permitted for load testing."""
        default_hosts = {"localhost", "127.0.0.1", "::1"}
        env_hosts = set(
            _parse_csv_list(os.getenv("ALLOWED_LOAD_TEST_HOSTS", ""))
        )
        return default_hosts | env_hosts

    @property
    def cors_origins(self) -> list[str]:
        return _parse_csv_list(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            )
        )


settings = Settings()
