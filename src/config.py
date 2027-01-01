import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = "Complaint Resolution Assistant API"
    version: str = "0.3.0"
    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str = "postgres"
    log_level: str = "INFO"
    database_url: str = field(default="", repr=False)


def get_settings():
    return Settings(
        db_host=os.getenv("DB_HOST", "127.0.0.1"),
        db_port=int(os.getenv("DB_PORT", "5432")),
        db_name=os.getenv("DB_NAME", "postgres"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        database_url=os.getenv("DATABASE_URL", ""),
    )