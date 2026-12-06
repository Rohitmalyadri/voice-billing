from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///data/billing.sqlite")
    secret_key: str = os.getenv("SECRET_KEY", "development-only-secret")
    app_pin: str = os.getenv("APP_PIN", "1234")
    app_env: str = os.getenv("APP_ENV", "development")


settings = Settings()
